# Qué es la fiabilidad

Compras dos fuentes de alimentación iguales. Una funciona diez años; la otra muere a los tres meses. ¿Era mala la segunda? ¿Tuviste mala suerte? ¿El fabricante mintió cuando ponía «MTBF: 100 000 horas» en la hoja? Las tres preguntas tienen respuesta, pero no se contestan con un multímetro: un aparato concreto no tiene fiabilidad, la tiene la **población** de aparatos iguales a él. Que uno falle pronto no dice casi nada; que fallen el 5 % en el primer año dice mucho, y dice además *qué tipo* de fallo es.

Este capítulo pone las palabras y las cuentas que usa el resto del libro: las cuatro funciones que describen cómo falla una población (fiabilidad, probabilidad de fallo, densidad y **tasa de fallos**), la **curva de la bañera** entendida como la suma de tres mecanismos distintos, qué significa de verdad un **MTBF** (y por qué un MTBF de un millón de horas no quiere decir que algo dure 114 años), la diferencia entre la **garantía legal** y la **vida de diseño**, la **disponibilidad** y cómo se combina la fiabilidad de las piezas en un sistema en **serie** o **redundante**. La estadística para estimar todo esto con pocos datos llega en el capítulo 2; la física de por qué fallan las piezas, en el 3 y el 4.

## Qué es un fallo

La definición clásica de **fiabilidad** tiene cuatro partes, y las cuatro importan: es la probabilidad de que un elemento **cumpla su función**, **en unas condiciones dadas**, **durante un tiempo dado**. Sin cualquiera de ellas la cifra no significa nada:

- **La función.** Un fallo es dejar de cumplirla, y eso hay que decidirlo antes de contar. Una fuente de 5 V que da 4,6 V, ¿ha fallado? Para una placa con el *brown-out* del ATmega en 4,3 V (capítulo 26 de *Electrónica digital*), todavía no; para un sensor que usa esa tensión como referencia, hace tiempo. Un condensador que ha perdido el 30 % de su capacidad no está roto, pero la hoja de datos lo da por muerto (lo verás en el capítulo 3).
- **Las condiciones.** Temperatura, tensión, humedad, vibración, ciclos de encendido. La misma fuente dura el doble a 40 °C que a 60 °C (capítulo 4). Una cifra de fiabilidad sin condiciones es publicidad.
- **El tiempo.** No es una propiedad fija: la fiabilidad a un año y a diez años son números distintos, y la relación entre ellos es justo lo que cuenta este capítulo. El «tiempo» puede ser horas de funcionamiento, años de calendario, ciclos de un relé o kilómetros: lo que haga envejecer al elemento.

Dos distinciones más que usa todo el libro. Un **fallo** es el suceso (la fuente deja de dar 5 V); un **modo de fallo** es cómo se manifiesta (salida a cero, salida alta, rizado excesivo); un **mecanismo de fallo** es la física que lo produce (el electrolito se seca, una soldadura se agrieta). Y los elementos **no reparables** (un condensador, un chip) se describen con el tiempo hasta el primer fallo; los **reparables** (una fuente, un coche) fallan, se reparan y vuelven a fallar, y ahí lo que interesa es el tiempo entre fallos. Las palabras MTTF y MTBF vienen de esa distinción.

## Cuatro funciones para un mismo fallo

Imagina que pones a funcionar 1000 placas iguales el mismo día y apuntas cuántas fallan cada año. Con esa tabla se calculan cuatro funciones, y conviene ver cada una en números antes de escribirla como fórmula:

- **F(t)**, la **probabilidad de fallo** (o función de distribución): la fracción de la población que ha fallado hasta el tiempo t. Empieza en 0 y sube hasta 1.
- **R(t) = 1 − F(t)**, la **fiabilidad** o función de supervivencia: la fracción que sigue funcionando.
- **f(t)**, la **densidad de fallos**: cuántos fallan por unidad de tiempo, como fracción de la población **inicial**. Es la pendiente de F.
- **h(t)**, la **tasa de fallos** (*hazard rate*): cuántos fallan por unidad de tiempo, como fracción de **los que quedan vivos**. Es la que contesta a la pregunta práctica: si mi placa ha llegado hasta hoy, ¿qué probabilidad tiene de fallar en el próximo año?

La diferencia entre f y h es la clave del capítulo. Una tabla de muestra, inventada para el ejemplo:

```python
nacen = 1000
fallos_por_año = [40, 18, 12, 11, 11, 12, 15, 22, 34, 50]

vivos = nacen
print("año  fallos  F      R      f      h")
for año, fallos in enumerate(fallos_por_año, start=1):
    f = fallos / nacen         # fracción de los que nacieron
    h = fallos / vivos         # fracción de los que llegaron vivos a este año
    vivos -= fallos
    F = 1 - vivos / nacen
    print(f"{año:3d}  {fallos:6d}  {F:.3f}  {1 - F:.3f}  {f:.3f}  {h:.3f}")

print(vivos, "siguen vivas al cabo de 10 años")  # => 775 siguen vivas al cabo de 10 años
```

```text
año  fallos  F      R      f      h
  1      40  0.040  0.960  0.040  0.040
  2      18  0.058  0.942  0.018  0.019
  3      12  0.070  0.930  0.012  0.013
  4      11  0.081  0.919  0.011  0.012
  5      11  0.092  0.908  0.011  0.012
  6      12  0.104  0.896  0.012  0.013
  7      15  0.119  0.881  0.015  0.017
  8      22  0.141  0.859  0.022  0.025
  9      34  0.175  0.825  0.034  0.040
 10      50  0.225  0.775  0.050  0.061
```

Fíjate en el año 10: fallan 50 placas, el 5 % de las que nacieron, pero el 6,1 % de las 825 que quedaban al empezarlo. Mientras quedan casi todas, f y h casi coinciden; cuando la población se ha reducido, h se separa hacia arriba. Y la forma de h cuenta una historia que la tabla de fallos esconde: alta al principio, baja y casi plana en el medio, alta otra vez al final. Es la curva de la bañera de la sección siguiente.

En tiempo continuo, las cuatro funciones se relacionan así:

- f(t) = dF/dt (la densidad es la pendiente de la probabilidad de fallo).
- h(t) = f(t) / R(t) (los que fallan ahora, entre los que quedan).
- R(t) = exp(−∫₀ᵗ h(u) du) (la fiabilidad se obtiene integrando la tasa de fallos).

La tercera es la que más se usa: si sabes cómo varía h con el tiempo, sabes todo lo demás. A la integral H(t) = ∫₀ᵗ h(u) du se la llama **tasa acumulada** (*cumulative hazard*). El caso más sencillo es una tasa constante, h = λ: entonces H = λt y R(t) = e^(−λt), la **exponencial**, que volverá en todo el capítulo. Una comprobación numérica de la tercera relación con una tasa que crece con el tiempo, integrando a mano con la regla del trapecio:

```python
import math

def h_creciente(t):
    """Tasa de fallos que crece con el cuadrado del tiempo (desgaste), en fallos/año."""
    return 0.003 * t**2

def fiabilidad_integrando(h, t, pasos=10_000):
    dt = t / pasos
    acumulada = sum((h(k * dt) + h((k + 1) * dt)) / 2 * dt for k in range(pasos))
    return math.exp(-acumulada)

# La integral exacta de 0,003·u² entre 0 y t es 0,001·t³
print(round(fiabilidad_integrando(h_creciente, 10), 4))  # => 0.3679
print(round(math.exp(-0.001 * 10**3), 4))  # => 0.3679
```

## La bañera: tres mecanismos sumados

La curva de la tasa de fallos de muchos productos tiene forma de bañera: alta al principio, baja y plana durante mucho tiempo, y creciente al final. Se suele dibujar como si fuera una ley de la naturaleza, pero es más útil entenderla como **la suma de tres poblaciones de fallos distintas**, cada una con su mecanismo:

- **Mortalidad infantil**: defectos de fabricación que esperan a la primera ocasión. Una soldadura fría, un chip con una grieta, un condensador con una impureza en el dieléctrico, un componente dañado por descarga electrostática al montarlo (capítulo 3). La tasa **baja** con el tiempo porque los defectuosos se van muriendo y dejan la población limpia. Es lo que elimina el **quemado** (*burn-in*): hacer funcionar las placas unas horas en caliente antes de venderlas, para que los defectuosos fallen en la fábrica y no en casa del cliente.
- **Fallos aleatorios**: sucesos externos que no dependen de la edad. Una sobretensión por un rayo, una descarga electrostática al tocar el conector, un golpe, un error de uso. La tasa es **constante**: a la sobretensión le da igual que la fuente tenga un año o cinco.
- **Desgaste**: el envejecimiento propiamente dicho. El electrolito que se evapora, la soldadura que se fatiga con los ciclos térmicos, los contactos de un relé que se erosionan, las escobillas de un motor. La tasa **sube** con el tiempo, cada vez más deprisa.

Cada una se modela con una distribución de **Weibull** (capítulo 2), cuya tasa de fallos es h(t) = (β/η)·(t/η)^(β−1): con β < 1 baja con el tiempo, con β = 1 es constante y con β > 1 sube. La bañera es la suma de tres de ellas. Los parámetros de este ejemplo son inventados pero verosímiles para un aparato electrónico de consumo; el tiempo, en horas de funcionamiento:

```python
def h_weibull(t, beta, eta):
    return beta / eta * (t / eta) ** (beta - 1)

INFANTIL = (0.5, 1e7)        # β < 1: la tasa baja
LAMBDA = 1e-6                # fallos aleatorios: 1 por millón de horas
DESGASTE = (4.0, 120_000)    # β > 1: la tasa sube; η ≈ 14 años de funcionamiento

def h_banera(t):
    return h_weibull(t, *INFANTIL) + LAMBDA + h_weibull(t, *DESGASTE)

def tasa_acumulada(t):
    """H(t): cada Weibull aporta (t/η)^β y la constante, λ·t."""
    (b1, e1), (b3, e3) = INFANTIL, DESGASTE
    return (t / e1) ** b1 + LAMBDA * t + (t / e3) ** b3

for horas in (10, 100, 1000, 10_000, 40_000, 80_000):
    print(f"{horas:6d} h  h = {h_banera(horas) * 1e6:6.2f} por millón de horas")

AÑO = 8766  # horas en un año (365,25 días)
for años in (1, 3, 10):
    print(años, "años:", round(math.exp(-tasa_acumulada(años * AÑO)), 3))
print(round(math.exp(-tasa_acumulada(3 * AÑO)), 3))  # => 0.923
```

```text
    10 h  h =  51.00 por millón de horas
   100 h  h =  16.81 por millón de horas
  1000 h  h =   6.00 por millón de horas
 10000 h  h =   2.60 por millón de horas
 40000 h  h =   3.03 por millón de horas
 80000 h  h =  11.44 por millón de horas
1 años: 0.962
3 años: 0.923
10 años: 0.627
```

![Gráfica con el tiempo de funcionamiento en el eje horizontal, en escala logarítmica de 10 a 100 000 horas, y la tasa de fallos en el vertical, también logarítmica, de 0,1 a 1000 fallos por millón de horas. Tres curvas finas: la mortalidad infantil, una recta que baja desde unos 160 por millón de horas a 1 hora; los fallos aleatorios, una recta horizontal en 1 por millón de horas; y el desgaste, que nace muy abajo y sube con pendiente pronunciada hasta cruzar las otras hacia las 40 000 horas. La curva gruesa es su suma: baja al principio, tiene un fondo casi plano de unas 3 por millón de horas entre 3000 y 40 000 horas, y sube al final. Es la forma de bañera.](figures/01-bathtub-sum.svg "La bañera es la suma de tres tasas: la infantil baja, la aleatoria es constante y la de desgaste sube")

Lo que dicen los números:

- **El fondo de la bañera no es la tasa aleatoria**: a 10 000 h la suma vale 2,6 por millón de horas, más del doble de la aleatoria, porque la infantil todavía no ha terminado de bajar y el desgaste ya ha empezado a subir. Por eso hablar de «la» tasa de fallos de un aparato, como si fuera un número, es una simplificación.
- **El primer año pesa casi como los dos siguientes juntos**: el 3,8 % falla el primer año y un 3,9 % más en los dos siguientes. Eso es la mortalidad infantil, y es lo que el quemado de un buen fabricante intenta que no le llegue al cliente.
- **A los diez años ha fallado el 37 %**, y cada vez más deprisa: con η = 120 000 h y β = 4, el desgaste es el que manda a partir de unas 40 000 horas, unos cuatro años y medio encendido.

No todos los productos tienen las tres partes. La electrónica sin piezas que se gasten (sin electrolíticos, ventiladores ni relés) puede tener un desgaste tan lejano que nunca se ve; un producto con buen quemado casi no tiene mortalidad infantil; un componente mecánico puede no tener tasa aleatoria apreciable. Y hay productos cuya tasa sube desde el primer día. La bañera es una forma frecuente, no una ley.

## Tasa de fallos, FIT, MTTF y MTBF

Para la parte plana de la bañera, la tasa de fallos se da como un número constante λ. Las unidades habituales:

- **Fallos por hora** (o por millón de horas, como en el bloque anterior).
- **FIT** (*failures in time*): fallos por cada 10⁹ horas de funcionamiento. Es la unidad de los fabricantes de semiconductores, porque sus tasas son tan bajas que en fallos por hora salen ceros a montones. 2 por millón de horas son 2000 FIT.

Y dos medias:

- **MTTF** (*mean time to failure*): el tiempo medio hasta el fallo, para elementos no reparables. Es la media de la distribución: MTTF = ∫₀^∞ R(t) dt.
- **MTBF** (*mean time between failures*): el tiempo medio entre fallos de un elemento reparable que se repara y sigue. En la práctica las hojas de datos usan MTBF para todo.

Si la tasa es constante, las dos valen **1/λ**. Ese «si» es enorme: es la suposición que hay detrás de casi todas las cifras de MTBF que verás publicadas, y solo vale en el fondo de la bañera.

```python
lam_fit = 2000
lam = lam_fit * 1e-9           # fallos por hora
print(round(1 / lam), "horas de MTBF")  # => 500000 horas de MTBF

# MTTF = ∫ R(t) dt; con R = exp(-λt) la integral exacta vale 1/λ
def mttf_integrando(R, t_max, pasos=200_000):
    dt = t_max / pasos
    return sum((R(k * dt) + R((k + 1) * dt)) / 2 * dt for k in range(pasos))

print(round(mttf_integrando(lambda t: math.exp(-lam * t), 20 / lam)))  # => 500000
```

## Lo que el MTBF no significa

Una fuente de alimentación con un MTBF de un millón de horas. Un millón de horas son 114 años. ¿Dura 114 años? Ni de lejos, y hay tres razones:

1. **El MTBF es una tasa disfrazada de tiempo.** Un MTBF de 10⁶ h significa λ = 10⁻⁶ fallos por hora en el fondo de la bañera: si tienes una flota grande funcionando, fallará una unidad por cada millón de horas acumuladas entre todas. Con 10 000 fuentes encendidas todo el año, unas 88 fallan cada año. Es una afirmación sobre la flota, no sobre la vida de una.
2. **Aun con tasa constante, muchas fallan mucho antes de la media.** Con la exponencial, R(MTBF) = e^(−1) = 0,368: cuando se llega al MTBF ha fallado el 63 % de la población. La exponencial tiene una cola larga a la derecha y la media queda muy por encima de la mediana.
3. **La cifra no incluye el desgaste.** El MTBF se calcula (o se mide en ensayos cortos, capítulo 2) en el fondo de la bañera. El electrolito de su condensador de salida se habrá secado a los 10 o 15 años (capítulo 3), y a partir de ahí la tasa ya no es 10⁻⁶. La **vida útil** (cuánto tiempo hasta que empieza el desgaste) es otra cifra, que en las fuentes buenas viene aparte, normalmente ligada a la temperatura.

```python
mtbf = 1e6
print(round(mtbf / AÑO, 2), "años")  # => 114.08 años

flota, horas_año = 10_000, AÑO
print(round(flota * horas_año / mtbf, 1), "fallos al año en la flota")  # => 87.7 fallos al año en la flota

for años in (1, 5, 10):
    p = 1 - math.exp(-años * AÑO / mtbf)
    print(años, "años:", f"{100 * p:.2f} % de las fuentes han fallado")
print(round(math.exp(-1), 3))  # => 0.368
```

```text
1 años: 0.87 % de las fuentes han fallado
5 años: 4.29 % de las fuentes han fallado
10 años: 8.39 % de las fuentes han fallado
```

La forma correcta de leer «MTBF de un millón de horas»: **durante su vida útil, y en las condiciones de la hoja, falla menos del 1 % al año**. Es una cifra buena, útil para calcular repuestos y comparar productos, pero no promete nada sobre cuánto vive cada aparato. Si te interesa cuánto dura, busca la vida útil o el B10 (el tiempo al que ha fallado el 10 %, capítulo 2), y comprueba a qué temperatura se dan.

!!! nota "MTBF calculado o medido"
    Cuando un fabricante da un MTBF, puede haberlo **medido** (un ensayo con muchas unidades, normalmente acelerado con temperatura) o **calculado** con una base de datos de tasas de fallos por componente: se suman las tasas de todas las piezas según su tipo, temperatura y carga. Las bases más citadas (MIL-HDBK-217F, SN 29500, IEC 61709) y por qué hay que tomar sus resultados con cautela están en el capítulo 2. Una cifra calculada debería decir con qué base y a qué temperatura; si no lo dice, compara con prudencia.

## Garantía legal frente a vida de diseño

La garantía es otra cifra de tiempo que se confunde con la fiabilidad. No lo es: es una **obligación legal del vendedor**, y su duración la fija la ley, no la ingeniería.

En la Unión Europea, la Directiva (UE) 2019/771 sobre compraventa de bienes fija un mínimo de dos años de responsabilidad del vendedor por las faltas de conformidad, y cada país puede alargarlo. España lo alargó: desde el 1 de enero de 2022, con el Real Decreto-ley 7/2021, el artículo 120 del texto refundido de la Ley General para la Defensa de los Consumidores y Usuarios dice que el empresario responde de las faltas de conformidad que «se manifiesten en un plazo de **tres años** desde la entrega en el caso de bienes». En los bienes de segunda mano se puede pactar un plazo menor, «que no podrá ser inferior a un año desde la entrega». Y el artículo 121 añade la **presunción**: lo que falle en los **dos primeros años** se presume que ya venía de fábrica, salvo prueba en contrario; a partir de ahí, es el consumidor quien tiene que demostrarlo. El artículo 127 bis obliga además al productor a mantener servicio técnico y **repuestos durante diez años** desde que el bien deja de fabricarse. (Todo esto, comprobado en el texto consolidado del BOE; el derecho a reparar de la UE y el resto de la normativa están en el capítulo 25.)

Desde la ingeniería, la garantía es un coste: cada aparato que falla dentro del plazo hay que repararlo o cambiarlo. Con la bañera del ejemplo, la fracción que falla en garantía se calcula directamente:

```python
def fallan_antes(años, horas_dia=24):
    """Fracción que falla antes de `años` de uso, con `horas_dia` horas de funcionamiento al día."""
    return 1 - math.exp(-tasa_acumulada(años * 365.25 * horas_dia))

print(f"{100 * fallan_antes(3):.1f} %")  # => 7.7 %
print(f"{100 * fallan_antes(3, horas_dia=4):.1f} %")  # => 2.5 %
print(f"{100 * fallan_antes(2):.1f} %")  # => 5.8 %
```

Un 7,7 % en tres años encendido siempre; un 2,5 % si se usa cuatro horas al día. Con 10 000 aparatos encendidos siempre y 30 € por reparación, unos 23 000 € de garantía. Fíjate en que pasar de dos a tres años de garantía añade un 1,9 % de fallos, cuando los dos primeros años sumaban un 5,8 %: la mortalidad infantil ya se manifestó en los dos primeros. Y en que las horas de uso cuentan tanto como el calendario: la ley mide años desde la entrega, pero los componentes envejecen con las horas encendidos (y con la temperatura).

La **vida de diseño** es otra cosa: cuánto tiempo quiere el fabricante que funcione el aparato en las condiciones previstas, antes de que el desgaste haga subir la tasa. Se decide eligiendo componentes (un electrolítico de 2000 h a 105 °C o uno de 10 000 h, capítulo 3), márgenes (capítulo 7) y temperaturas de trabajo. Un producto puede tener tres años de garantía y una vida de diseño de cinco, o de veinte. La garantía solo asegura que **los defectos de fabricación** se pagan; que dure más es una decisión de diseño, y este libro trata de cómo se toma.

## Disponibilidad

Para un elemento reparable, a veces importa menos cuánto tarda en fallar que **cuánto tiempo está funcionando**. Un router de una oficina que falla una vez al año y se cambia en diez minutos molesta menos que uno que falla cada cinco años pero tarda tres semanas en volver del servicio técnico. Esa idea se mide con la **disponibilidad**: la fracción del tiempo que el elemento funciona.

A = MTBF / (MTBF + MTTR)

donde **MTTR** (*mean time to repair*) es el tiempo medio desde que falla hasta que vuelve a funcionar: diagnosticar, conseguir la pieza, repararlo, probarlo. Se expresa a menudo en «nueves»: 99,9 % son «tres nueves», casi nueve horas paradas al año.

```python
def disponibilidad(mtbf, mttr):
    return mtbf / (mtbf + mttr)

def parado_al_año(a):
    return (1 - a) * AÑO

casos = {
    "al servicio técnico (3 semanas)": (50_000, 21 * 24),
    "lo repara el usuario (1 día)": (50_000, 24),
    "repuesto en la estantería (30 min)": (50_000, 0.5),
}
for nombre, (mtbf, mttr) in casos.items():
    a = disponibilidad(mtbf, mttr)
    print(f"{nombre:36s} A = {100 * a:.4f} %  {parado_al_año(a):6.1f} h paradas al año")
print(round(100 * disponibilidad(50_000, 0.5), 4))  # => 99.999
```

```text
al servicio técnico (3 semanas)      A = 99.0021 %    87.5 h paradas al año
lo repara el usuario (1 día)         A = 99.9520 %     4.2 h paradas al año
repuesto en la estantería (30 min)   A = 99.9990 %     0.1 h paradas al año
```

Con el mismo MTBF, la disponibilidad pasa de dos nueves a cinco solo cambiando cómo se repara. Es el argumento de ingeniería detrás del diseño para reparar (capítulo 25 de *Diseño de placas*) y del derecho a reparar (capítulo 25): reducir el MTTR es tan eficaz como alargar el MTBF, y a menudo mucho más barato.

## Sistemas en serie y en paralelo

Un aparato está hecho de bloques, y su fiabilidad sale de la de cada uno. La herramienta es el **diagrama de bloques de fiabilidad**: no dibuja cómo se conecta el circuito, sino **qué tiene que funcionar** para que el sistema funcione. Dos casos básicos, suponiendo que los bloques fallan de forma **independiente**:

- **En serie**: el sistema funciona solo si funcionan todos. R_sistema = R₁ · R₂ · … · Rₙ. Con tasas constantes, las tasas se suman: λ_sistema = λ₁ + λ₂ + … Por eso un sistema con muchas piezas es menos fiable que cualquiera de ellas.
- **En paralelo** (redundancia): el sistema funciona si funciona al menos uno. Falla solo si fallan todos: 1 − R_sistema = (1 − R₁)·(1 − R₂)·…

Y un caso intermedio frecuente, **k de n**: funciona si funcionan al menos k de n bloques iguales (dos de tres sensores que votan, por ejemplo).

![Diagrama de bloques de fiabilidad con dos filas. Arriba, un sistema en serie: cinco cajas una detrás de otra, unidas por una línea de izquierda a derecha, rotuladas fuente 0,95, regulador 0,99, microcontrolador 0,995, conector 0,98 y relé 0,97, y a la derecha el resultado, R igual a 0,89. Abajo, la misma cadena con la fuente duplicada: dos cajas de fuente de 0,95 una encima de otra, en paralelo, que se unen antes de seguir por el regulador, el microcontrolador, el conector y el relé; el bloque de las dos fuentes vale 0,9975 y el sistema, R igual a 0,93.](figures/01-series-parallel.svg "En serie, las fiabilidades se multiplican; duplicar el bloque más débil sube el sistema de 0,89 a 0,93")

```python
from math import comb, prod

def serie(*rs):
    return prod(rs)

def paralelo(*rs):
    return 1 - prod(1 - r for r in rs)

def k_de_n(k, n, r):
    """Funciona si funcionan al menos k de n bloques iguales e independientes."""
    return sum(comb(n, i) * r**i * (1 - r) ** (n - i) for i in range(k, n + 1))

# Fiabilidad de cada bloque a 3 años (inventadas para el ejemplo)
fuente, regulador, mcu, conector, rele = 0.95, 0.99, 0.995, 0.98, 0.97
print(round(serie(fuente, regulador, mcu, conector, rele), 3))  # => 0.89
print(round(paralelo(fuente, fuente), 4))  # => 0.9975
print(round(serie(paralelo(fuente, fuente), regulador, mcu, conector, rele), 3))  # => 0.934
print(round(k_de_n(2, 3, 0.95), 5))  # => 0.99275
```

Duplicar la fuente, el bloque más débil, sube el sistema de 0,89 a 0,934; duplicar el microcontrolador apenas lo movería. **Se refuerza el eslabón más débil**, y para saber cuál es hace falta esta cuenta. Dos sensores de tres que votan (0,99275) son mejores que uno solo (0,95) pero peores que dos en paralelo (0,9975): a cambio, la votación detecta un sensor que da un valor *erróneo*, no solo uno que se calla.

La redundancia tiene tres trampas que las fórmulas esconden:

- **La independencia.** Las dos fuentes de un servidor enchufadas a la misma regleta fallan juntas cuando salta la regleta. Son los **fallos de causa común**: un rayo, un lote defectuoso, la misma temperatura excesiva. Basta un 5 % de fallos comunes para que la redundancia pierda buena parte de su ventaja (ejercicio 3).
- **El fallo oculto.** Si una de las dos fuentes muere y nadie se entera, el sistema sigue funcionando con una sola, y su fiabilidad real es la de una. La redundancia solo vale si se **vigila**: un LED por fuente, una alarma, un autotest. Es la avería de este capítulo.
- **El bloque que une.** Los diodos que juntan las dos fuentes, o el conmutador que pasa de una a otra, están en serie con el conjunto. Si fallan en cortocircuito o en abierto, se llevan la redundancia por delante.

## En la mesa

Monta una alimentación redundante con dos fuentes de 5 V y dos diodos Schottky, la forma más simple de «OR» de alimentaciones, y mide cómo se reparten la carga. Necesitas dos fuentes de 5 V de baja tensión: dos cargadores USB homologados con un cable cortado o un adaptador de bornes, dos *power banks*, o las dos salidas de una fuente de laboratorio. Nada que se abra ni que toque la red. Cada fuente va al ánodo de un diodo (SS34, 1N5819 o similar); los dos cátodos se unen y alimentan una carga de 100 Ω y 1 W. Mide con el multímetro:

1. La tensión de cada fuente en vacío (sin conectar).
2. Con todo conectado, la tensión en la carga y la caída en cada diodo.
3. La corriente de cada rama (intercalando el multímetro en cada ánodo, de una en una).
4. Desconecta una fuente: la carga debe seguir alimentada. Mide de nuevo la tensión de la carga.

Lo que vas a ver: aunque las dos fuentes «den 5 V», casi nunca dan exactamente lo mismo, y unas decenas de milivoltios de diferencia bastan para que una se lleve casi toda la corriente. El cálculo, con el modelo `DSS34` de *Electrónica de potencia* (corriente de saturación de 5 µA, coeficiente de emisión 1,1 y 25 mΩ en serie) y dos fuentes de 5,10 y 5,05 V:

```python
VT = 0.025693           # tensión térmica a 25 °C, en voltios
IS, N, RS = 5e-6, 1.1, 0.025

def biseccion(f, a, b, iteraciones=100):
    """Raíz de f entre a y b (f tiene que cambiar de signo)."""
    fa = f(a)
    for _ in range(iteraciones):
        m = (a + b) / 2
        if (f(m) > 0) == (fa > 0):
            a, fa = m, f(m)
        else:
            b = m
    return (a + b) / 2

def i_diodo(v):
    """Corriente del diodo con su resistencia serie: v = n·Vt·ln(1 + i/Is) + i·Rs."""
    if v <= 0:
        return 0.0
    return biseccion(lambda i: N * VT * math.log1p(i / IS) + i * RS - v, 0, 10)

def reparto(v1, v2, r_carga=100):
    vout = biseccion(lambda v: i_diodo(v1 - v) + i_diodo(v2 - v) - v / r_carga, 0, max(v1, v2))
    return vout, i_diodo(v1 - vout), i_diodo(v2 - vout)

vout, i1, i2 = reparto(5.10, 5.05)
print(round(vout, 3), "V en la carga")  # => 4.844 V en la carga
print(round(i1 * 1e3, 1), "mA y", round(i2 * 1e3, 1), "mA")  # => 41.2 mA y 7.2 mA
vout, i1, i2 = reparto(5.10, 0)
print(round(vout, 3), "V con una sola fuente")  # => 4.839 V con una sola fuente
```

Con 50 mV de diferencia, la fuente alta da casi seis veces más corriente que la baja; con 100 mV, la baja apenas aportaría nada. Y al quitar la fuente baja, la carga solo baja 5 mV: **el fallo de una fuente no se nota en la salida**. Esa es la virtud de la redundancia y, a la vez, su trampa. Tus números serán otros (dependen de tus fuentes y tus diodos), pero el patrón será el mismo.

## Avería

Montas la alimentación redundante para una placa con ATmega que registra temperaturas en un invernadero, con dos cargadores USB. Funciona un año sin problemas. Un día se corta la luz de uno de los dos enchufes (el diferencial de esa línea salta) y la placa se apaga. «Imposible», piensas, «tenía dos fuentes». Al revisarla en el taller mides:

- La fuente A, en vacío: 0 V. Está muerta, y por el polvo acumulado en sus conectores lleva así bastante tiempo.
- La fuente B, en vacío: 5,08 V. Funciona.
- El diodo de la rama B, en prueba de diodo del multímetro: 0,18 V en directa, abierto en inversa. Bien.
- Las dos fuentes estaban enchufadas a la misma regleta, y la regleta a la línea que saltó.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Hay **dos fallos de la redundancia**, ninguno de ellos electrónico:

1. **Un fallo oculto.** La fuente A murió hace meses y, como muestra el cálculo de la mesa, la salida apenas cambió unos milivoltios: nadie se enteró. Desde ese día, el sistema era una fuente sola. La fiabilidad real no era la de dos fuentes en paralelo, sino la de una.
2. **Un fallo de causa común.** Aunque A hubiera estado viva, las dos fuentes colgaban de la misma regleta y la misma línea: el corte se las llevaba a las dos. El diagrama de bloques correcto tenía la regleta y la línea **en serie** con el bloque de las dos fuentes.

La reparación es cambiar la fuente A, pero la corrección es de diseño: vigilar cada rama (un divisor desde cada ánodo a una entrada analógica del ATmega, o un LED por fuente, y un aviso cuando una cae) y alimentar cada fuente desde una línea distinta. Sin vigilancia, la redundancia solo retrasa el momento en que te enteras de que no la tenías.
</details>

## Resumen

- La fiabilidad es la probabilidad de cumplir una función, en unas condiciones, durante un tiempo; un aparato concreto no tiene fiabilidad, la tiene su población.
- Cuatro funciones: F (fallados), R = 1 − F (vivos), f (densidad: fallan ahora entre los que nacieron) y h (tasa: fallan ahora entre los que quedan). R(t) = exp(−∫h).
- La bañera es la suma de tres tasas: mortalidad infantil (baja: defectos de fabricación), aleatoria (constante: sucesos externos) y desgaste (sube: envejecimiento).
- Un MTBF es una tasa constante disfrazada de tiempo: 10⁶ h son 114 años, pero solo significan que, en su vida útil, falla menos del 1 % al año. Al llegar al MTBF ha fallado el 63 %, y el desgaste no está incluido.
- La garantía legal en España es de tres años para bienes nuevos (art. 120 del TRLGDCU, desde 2022), con presunción de dos; la vida de diseño es una decisión de ingeniería distinta.
- Disponibilidad A = MTBF/(MTBF + MTTR): reducir el tiempo de reparación vale tanto como alargar el MTBF.
- En serie, las fiabilidades se multiplican; en paralelo, se multiplican las probabilidades de fallo. La redundancia necesita independencia, vigilancia y un elemento de unión fiable.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una hoja de datos dice «MTBF: 200 000 h a 25 °C». Tu flota tiene 50 unidades encendidas siempre. ¿Cuántos fallos esperas al año? ¿Qué fracción ha fallado a los 5 años, si solo hubiera fallos aleatorios? ¿Por qué la cifra real puede ser mayor?</summary>

λ = 1/200 000 = 5·10⁻⁶ fallos por hora. 50 unidades × 8766 h = 438 300 horas al año, que por λ dan unos 2,2 fallos al año. A 5 años, F = 1 − e^(−5·8766/200 000) = 1 − e^(−0,219) ≈ 19,7 %:

```python
lam = 1 / 200_000
print(round(50 * AÑO * lam, 2))  # => 2.19
print(round(100 * (1 - math.exp(-5 * AÑO * lam)), 1))  # => 19.7
```

La cifra real puede ser mayor por tres razones: la hoja da el MTBF **a 25 °C**, y tu aparato dentro de una caja estará más caliente (el capítulo 4 cuenta cuánto acelera eso los fallos); la cifra no incluye la mortalidad infantil ni el desgaste; y si es un MTBF calculado con una base de datos de componentes, puede no parecerse a la realidad (capítulo 2).
</details>

<details class="ej" markdown="1">
<summary>2. Con la tabla de las 1000 placas, calcula la tasa de fallos del año 1 y la del año 5. ¿Tiene sentido hacer un quemado de las placas? ¿Cuánto debería durar?</summary>

Del bloque de la tabla: h = 0,040 el año 1 y 0,012 el año 5. La tasa del primer año es más del triple de la del fondo: hay mortalidad infantil clara, así que un quemado tiene sentido. Debería durar lo bastante para que la tasa baje cerca del fondo, pero no tanto que consuma vida útil: en la tabla, la tasa ya es casi plana en el año 3. Con datos anuales no se puede afinar más; en la práctica, se mira la tasa en las primeras horas o semanas (los quemados industriales duran de horas a días, normalmente en caliente para acelerarlos, capítulo 4) y se busca el punto en el que deja de bajar. Ojo: el quemado elimina defectos, pero también gasta vida de las placas buenas. Si la mortalidad infantil es pequeña, sale más barato pagar la garantía.
</details>

<details class="ej" markdown="1">
<summary>3. Dos fuentes en paralelo con R = 0,95 cada una a tres años. Supón que el 5 % de los fallos de cada fuente es de causa común (los dos fallan a la vez: un rayo, la regleta). ¿Cuánto vale ahora el sistema?</summary>

El modelo más sencillo (el «factor β» de los fallos de causa común) parte la probabilidad de fallo de cada fuente, Q = 1 − R = 0,05, en una parte independiente, Q_i = (1 − β)·Q, y una común, Q_c = β·Q, que tumba a las dos a la vez. El sistema falla si ocurre la parte común o si fallan las dos de forma independiente:

```python
Q, beta = 0.05, 0.05
q_ind, q_comun = (1 - beta) * Q, beta * Q
r_sistema = (1 - q_comun) * (1 - q_ind**2)
print(round(r_sistema, 4))  # => 0.9952
print(round(1 - paralelo(0.95, 0.95), 4), round(1 - r_sistema, 4))  # => 0.0025 0.0048
```

La probabilidad de fallo del sistema casi se duplica, de 0,25 % a 0,48 %: un 5 % de fallos comunes se come la mitad de la ventaja de la redundancia. Por eso en los sistemas críticos las fuentes redundantes van a líneas distintas, a veces con fabricantes distintos (para que un defecto de lote no las afecte a las dos).
</details>
