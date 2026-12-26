# Derating y márgenes

Una hoja de datos dice que una resistencia aguanta 0,6 W, que un condensador aguanta 6,3 V y que un MOSFET aguanta 47 A. Ninguna de las tres cifras significa «hasta aquí, sin problema»: son límites medidos en unas condiciones concretas (una temperatura, una vida, una deriva admisible) que en tu aparato casi nunca se dan. Diseñado justo en el límite, el componente funciona el día de la prueba y falla meses después, cuando el verano calienta la caja.

El ***derating*** (reducción de esfuerzos, en las normas en castellano) es la práctica de trabajar por debajo de esos límites, con un margen calculado contra un mecanismo de fallo concreto. El capítulo 2 de *Electrónica de potencia* ya dio las reglas de taller (la unión por debajo de 100–125 °C, la resistencia a la mitad, el condensador al 80 %) y el 4 contó que un cerámico pierde capacidad con la tensión y que un electrolítico vive menos cuanto más caliente está. Aquí vas a ver **de dónde salen** esos márgenes: qué dicen las normas que los fijan, cómo se leen las curvas de las hojas de datos para cada familia, por qué cada margen protege de algo físico y cuándo un margen deja de servir. Al terminar sabrás justificar cada cifra de una tabla de *derating* en lugar de copiarla.

## Esfuerzo frente a resistencia

Un componente falla cuando el **esfuerzo** que recibe (tensión, corriente, temperatura) supera su **resistencia** (la tensión que rompe su dieléctrico, la temperatura a la que su soldadura se agrieta). Ninguna de las dos cosas es un número fijo. La resistencia varía de una pieza a otra, como cualquier magnitud fabricada (lo verás con las tolerancias en el capítulo 6), y además **baja con el tiempo**: los mecanismos de los capítulos 3 y 4 la van gastando. El esfuerzo también varía: la tensión de una fuente tiene picos, el ambiente cambia con la estación. Si las dos distribuciones se solapan, una parte de las piezas falla. Es el modelo de **interferencia esfuerzo-resistencia**.

Si las dos son normales e independientes, su diferencia (resistencia menos esfuerzo) también es normal, con media igual a la diferencia de medias y desviación típica igual a la raíz de la suma de los cuadrados, como en la suma en cuadratura del capítulo 6. La probabilidad de fallo es la de que esa diferencia sea negativa. Con unos números de ejemplo (supuestos, para ver la forma de la cuenta): un dieléctrico que rompe a 60 V de media con 5 V de dispersión, y una tensión aplicada de 40 V con 4 V de dispersión por los picos:

```python
import math
from statistics import NormalDist

def p_fallo(resistencia, esfuerzo):
    """Probabilidad de que el esfuerzo supere a la resistencia (las dos, normales e independientes)."""
    diferencia = NormalDist(resistencia.mean - esfuerzo.mean,
                            math.hypot(resistencia.stdev, esfuerzo.stdev))
    return diferencia.cdf(0)

pieza = NormalDist(60, 5)
print(f"{p_fallo(pieza, NormalDist(40, 4)):.1e}")  # => 8.9e-04
print(f"{p_fallo(pieza, NormalDist(30, 3)):.1e}")  # => 1.3e-07
# La pieza envejece: su resistencia media baja a 50 V con la misma dispersión
print(f"{p_fallo(NormalDist(50, 5), NormalDist(40, 4)):.1e}")  # => 5.9e-02
```

![Gráfica de densidades de probabilidad frente a la tensión, de 10 a 85 V. Tres campanas: el esfuerzo con margen, discontinua y amarilla, centrada en 30 V; el esfuerzo, negra, centrada en 40 V; y la resistencia de las piezas, azul y más ancha, centrada en 60 V. Una flecha señala hacia los 50 V la zona donde se solapan la cola derecha del esfuerzo y la cola izquierda de la resistencia, rotulada «solape: fallos». La campana del esfuerzo con margen apenas toca la de la resistencia.](figures/07-stress-strength.svg "Las piezas que fallan son las del solape: bajar el esfuerzo lo vacía mucho más deprisa de lo que parece")

Tres lecciones, que valen para todo el capítulo:

- **El margen trabaja en las colas.** Bajar el esfuerzo un 25 % no reduce los fallos un 25 %: los divide por casi siete mil, porque una cola normal cae de forma exponencial.
- **El envejecimiento se come el margen.** Si la resistencia media baja a 50 V con los años, los fallos pasan de uno entre mil a seis entre cien. El margen de *derating* es, sobre todo, margen para el final de la vida.
- **Importa la dispersión**, no solo la media: piezas más dispersas o picos que no conocías llenan el solape. Por eso el *derating* se aplica al **peor** esfuerzo (el pico, el peor día), no al típico.

## Qué es una tabla de *derating*

Una tabla de *derating* da, para cada familia de componentes y cada parámetro, la **relación de carga** máxima (*load ratio*): el esfuerzo aplicado dividido entre el nominal de la hoja. Las más citadas vienen de la industria espacial, donde nadie puede ir a cambiar una pieza:

- La práctica PD-ED-1201 del Goddard Space Flight Center de la NASA («EEE Parts Derating») resume los niveles típicos de la antigua MIL-STD-975 en una tabla de una página: condensadores al 60 % de su tensión, resistencias al 60 % de su potencia, semiconductores al 50 % de su potencia y al 75 % de su tensión con la unión por debajo de 110 °C, relés y conectores al 50 % de su corriente.
- La norma europea ECSS-Q-ST-30-11C Rev.2 (*Derating — EEE components*, de la ESA, 23 de junio de 2021) es mucho más detallada, familia por familia. Algunas filas que vas a usar en este capítulo: para los MOSFET (tabla 6-36), V_DS al 80 %, V_GS al 75 %, I_D al 75 %, potencia al 65 % y la unión a 110 °C o a T_j,máx − 40 °C, lo que sea menor; para los cerámicos (tabla 6-1), la tensión al 60 % hasta 85 °C de cápsula, bajando al 40 % a 110 °C; para las resistencias de película metálica de tipo RLR (tabla 6-26), la tensión al 80 % y la potencia al 50 % hasta 70 °C, bajando a cero a 125 °C; para los conectores (tabla 6-10), la corriente al 50 % y la temperatura 30 °C por debajo de su máximo.

Son normas para naves espaciales, con misiones de quince años sin mantenimiento: en un aparato de consumo, aplicarlas al pie de la letra sale caro. Lo que conviene copiar es el **método**: un margen por parámetro, sobre el peor caso y justificado. Y fíjate en que las buenas no dan un número sino una curva que baja con la temperatura: el 60 % de la tensión a 25 °C no es lo mismo que a 100 °C.

## Resistencias: la potencia es temperatura

Una resistencia no «aguanta vatios»: aguanta una **temperatura de película**. La potencia que disipa la calienta por encima del aire que la rodea, y lo que se gasta (la película se oxida, los átomos del metal se difunden, la soldadura se fatiga) depende de esa temperatura. La hoja de las resistencias de película metálica profesionales MBA/SMA 0204, MBB/SMA 0207 y MBE/SMA 0414 de Vishay Beyschlag (documento 28766, revisión de julio de 2018) lo deja claro porque da **dos** potencias nominales para la misma pieza. La MBB/SMA 0207, el tamaño de una resistencia de 1/4 W de toda la vida:

- **Modo estándar**: 0,4 W a 70 °C, con la película a 125 °C como máximo.
- **Modo potencia**: 0,6 W a 70 °C, con la película a 155 °C como máximo.

Por encima de 70 °C de ambiente, la potencia admisible baja en línea recta hasta cero a la temperatura máxima de la película: es la **curva de *derating***, la de la figura. La misma hoja da la subida de temperatura de la superficie frente a la potencia, que para la 0207 llega a unos 85 K con 0,6 W: es decir, una resistencia térmica de unos 140 K/W hacia el aire, la misma que implica la curva (85 K en 0,6 W, o 55 K en 0,4 W).

![Gráfica de la potencia admisible, en tanto por ciento de la nominal, frente a la temperatura ambiente junto a la resistencia, de −55 a 180 °C. Tres curvas: la del modo potencia, azul y gruesa, plana al 100 % hasta 70 °C y que baja en línea recta hasta cero a 155 °C; la del modo estándar, negra, plana al 100 % hasta 70 °C y que llega a cero a 125 °C; y la de la norma espacial ECSS para resistencias de tipo RLR, discontinua y amarilla, plana al 50 % hasta 70 °C y que baja a cero a 125 °C. Una nota marca la rodilla común a 70 °C.](figures/07-resistor-derating.svg "La misma resistencia con dos curvas de su fabricante y la de una norma espacial: las tres limitan la temperatura de la película")

¿Por qué dos modos? Porque la hoja también da cuánto deriva el valor trabajando a la potencia nominal, y ahí está el precio de cada uno. En la 0207, tras 1000 h, como mucho un 0,25 % en modo estándar y un 0,5 % en modo potencia; tras 8000 h, un 0,5 % frente a un 1 %; y en modo estándar da incluso una cifra para 225 000 h, un 1,5 %. La propia hoja lo explica: estas resistencias no tienen una vida limitada dentro de sus márgenes, pero la deriva acumulada puede salirse de lo que tu aplicación admite, y eso fija su **vida funcional**. Es el *derating* visto desde el otro lado: más temperatura no rompe la resistencia, la descalibra antes. Para el divisor de una referencia o la ganancia de un amplificador (el capítulo 27 de *Electrónica analógica*), eso es una avería aunque nada se queme.

```python
def p_admisible(t_amb, p70, t_pelicula):
    """Potencia admisible con la curva del fabricante: plana hasta 70 °C, recta hasta t_pelicula."""
    if t_amb <= 70:
        return p70
    return max(0.0, p70 * (t_pelicula - t_amb) / (t_pelicula - 70))

R_TERMICA = 85 / 0.6          # K/W: la subida de 85 K con 0,6 W de la hoja (0207)
print(round(R_TERMICA))  # => 142
# Dentro de una caja a 85 °C, ¿cuánto admite cada modo y cuánto la norma espacial?
print(round(p_admisible(85, 0.6, 155), 3), round(p_admisible(85, 0.4, 125), 3))  # => 0.494 0.291
print(round(p_admisible(85, 0.6 * 0.5, 125), 3))  # => 0.218
# Con 0,25 W y 50 °C de ambiente, la película queda a:
print(round(50 + 0.25 * R_TERMICA))  # => 85
```

La curva tampoco muestra otros dos límites. La **tensión**: la 0207 admite 350 V, y por encima de la resistencia crítica U²/P = 350²/0,6 ≈ 204 kΩ manda la tensión y no la potencia (una de 1 MΩ con 350 V solo disipa 0,12 W y ya está en su máximo); el mecanismo es otro, arcos entre las espiras del corte de la película, y por eso la ECSS lo limita aparte, al 80 %. Y la **soldadura**, que la hoja de Vishay menciona en su nota de aplicación: la temperatura de la película llega por los terminales a la unión soldada, que sufre sus ciclos durante años (capítulo 4). El fallo de una resistencia caliente muchas veces no está en ella, sino en una soldadura agrietada junto a una mancha tostada en el FR-4.

## Cerámicos: la tensión que se come la capacidad

El capítulo 4 de *Electrónica de potencia* ya contó que un cerámico de clase 2 pierde capacidad con la tensión continua. Aquí lo vas a cuantificar con una pieza concreta y a ver qué tiene que ver con el *derating*. La hoja del GRM188R60J106ME47 de Murata (10 µF, X5R, 6,3 V, encapsulado 0603; ficha de producto actualizada el 24 de marzo de 2026) incluye la curva «C-DC bias», medida a 25 °C con 0,5 V eficaces. Leída en la gráfica: un −10 % con 1 V, un −30 % con 2 V, un −47 % con 3 V, un −60 % con 4 V, un −69 % con 5 V y un −77 % con los 6,3 V nominales.

![Gráfica de la capacidad efectiva, de 0 a 12 µF, frente a la tensión continua aplicada, de 0 a 7 V, de un cerámico X5R de 10 µF y 6,3 V en 0603. La curva azul parte de 10 µF a 0 V, baja a 9 µF a 1 V, a 7 µF a 2 V, a 4 µF a 4 V y termina en unos 2,3 µF a 6,3 V. Una línea discontinua horizontal marca los 10 µF nominales. Dos líneas verticales amarillas marcan 3,3 V, donde quedan 4,9 µF, y 5 V, donde quedan 3,1 µF. Una marca corta en 3,78 V señala el 60 % de la tensión nominal.](figures/07-mlcc-bias-curve.svg "Un cerámico de 10 µF y 6,3 V, según la curva de su fabricante: a 5 V quedan 3 µF")

Con la tensión pasan dos cosas en el dieléctrico. La pérdida de capacidad es reversible: los dominios polarizados del titanato de bario se alinean con el campo y dejan de responder a la señal pequeña. Pero el campo también **envejece** el dieléctrico: las vacantes de oxígeno migran despacio hacia un electrodo, la resistencia de aislamiento baja y, al final, la capa rompe, tanto antes cuanto más campo y más temperatura, y en un 0603 de 10 µF las capas son de pocos micrómetros. El 60 % de la ECSS protege de lo segundo; la curva del fabricante avisa de lo primero.

El presupuesto de capacidad efectiva junta todas las causas. Para el mismo condensador en una línea de 3,3 V que puede llegar a 85 °C, con su tolerancia de ±20 % (la M del código) y la curva «C-Temp» de la misma hoja, que a 85 °C marca un −10 %:

```python
CURVA = [(0, 0), (0.5, -3), (1, -10), (1.5, -20), (2, -30), (2.5, -39), (3, -47),
         (3.5, -54), (4, -60), (4.5, -65), (5, -69), (5.5, -72), (6, -75), (6.3, -77)]

def factor_tension(v):
    """Lo que queda de la capacidad con v voltios, interpolando la curva leída de la hoja."""
    for (v0, c0), (v1, c1) in zip(CURVA, CURVA[1:]):
        if v0 <= v <= v1:
            return 1 + (c0 + (c1 - c0) * (v - v0) / (v1 - v0)) / 100
    raise ValueError(v)

print(round(10 * factor_tension(3.3), 1), round(10 * factor_tension(5.0), 1))  # => 4.9 3.1
c_min = 10e-6 * 0.80 * factor_tension(3.3) * 0.90      # tolerancia, tensión y temperatura
print(round(c_min * 1e6, 1), "µF")  # => 3.5 µF
print(round(0.6 * 6.3, 2), 3.3 <= 0.6 * 6.3, 5.0 <= 0.6 * 6.3)  # => 3.78 True False
```

El «10 µF» de la lista de materiales es, en el peor caso, 3,5 µF, y si el regulador pide un mínimo de capacidad en su salida para ser estable, la cuenta se hace con los 3,5. Falta una partida que esta ficha no da: los cerámicos de clase 2 también pierden capacidad con el tiempo (envejecimiento); búscala en la especificación completa. Y para recuperar margen no basta con «10 µF de 10 V»: a igual capacidad manda el volumen de dieléctrico, y hay que mirar la curva de la pieza candidata.

## Electrolíticos: la vida es la temperatura del núcleo

Un electrolítico de aluminio es el único componente común con una **vida especificada** en horas, porque su electrolito líquido se evapora a través del cierre (capítulo 3). Lo que su hoja llama *endurance* no es el tiempo hasta que falla, sino hasta que se sale de unos criterios. En la serie UHE de Nichicon (la hoja que cita «4000 hours to 10000 hours»), la prueba es a 105 °C con la tensión nominal y el rizado nominal, y al final la capacidad debe seguir dentro de ±25 % de la inicial, el factor de pérdidas por debajo del doble del especificado y la corriente de fugas en su límite inicial. Y la duración depende del tamaño y de la tensión:

| Tensión nominal | φD ≤ 6,3 mm | φD = 8 y 10 mm | φD ≥ 12,5 mm |
|---|---|---|---|
| 6,3 a 10 V | 4000 h | 6000 h | 8000 h |
| 16 a 100 V | 5000 h | 7000 h | 10 000 h |

Las latas grandes duran más porque tienen más electrolito que perder por el mismo cierre. Tomemos uno concreto de la tabla de dimensiones: el UHE1C102MPD, de 1000 µF y 16 V en 10 × 20 mm, con una impedancia de 0,046 Ω a 100 kHz y 20 °C y una corriente de rizado nominal de 1400 mA eficaces a 105 °C y 100 kHz. A 120 Hz (el rizado de un rectificador de red) admite menos: su tabla de coeficientes da 0,75 para capacidades de 390 a 1000 µF.

La temperatura que cuenta en la regla de los 10 °C (que el capítulo 4 justifica con la ley de Arrhenius y cuyos límites discute) es la del **núcleo**, que es la del ambiente más la que añade su propio rizado. Para estimar esa subida hace falta la resistencia térmica de la lata hacia el aire. La hoja no la da; una estimación con el coeficiente de convección de aire en calma que usa el capítulo 19 de *Diseño de placas* (unos 10 W/(m²·K), aquí con algo más por la radiación) y la superficie del cilindro:

```python
def vida_horas(vida_nominal, t_nominal, t_nucleo):
    """Regla de los 10 °C: la vida se duplica por cada 10 °C por debajo de la nominal."""
    return vida_nominal * 2 ** ((t_nominal - t_nucleo) / 10)

D, L = 10e-3, 20e-3
area = math.pi * D * L + math.pi * D ** 2 / 4          # lateral y la cara de arriba
r_lata = 1 / (12 * area)                               # K/W, con h ≈ 12 W/(m²·K) (estimación)
esr = 0.046                                            # Ω: la impedancia a 100 kHz, como ESR
print(round(r_lata), "K/W")  # => 118 K/W

for i_rizado in (0.7, 1.4):
    sube = i_rizado ** 2 * esr * r_lata
    for t_amb in (45, 65):
        h = vida_horas(7000, 105, t_amb + sube)
        print(f"{i_rizado} A, {t_amb} °C: núcleo a {t_amb + sube:4.1f} °C, {h / 8760:4.1f} años")
print(round(1.4 * 0.75, 2), "A a 120 Hz")  # => 1.05 A a 120 Hz
```

```text
0.7 A, 45 °C: núcleo a 47.7 °C, 42.5 años
0.7 A, 65 °C: núcleo a 67.7 °C, 10.6 años
1.4 A, 45 °C: núcleo a 55.6 °C, 24.5 años
1.4 A, 65 °C: núcleo a 75.6 °C,  6.1 años
```

Con el rizado nominal, la lata se calienta unos 11 °C por sí sola (una estimación gruesa: la impedancia a 100 kHz no es exactamente la ESR y la convección depende de lo que haya alrededor), y eso le quita casi la mitad de la vida. El *derating* de un electrolítico tiene tres partes y la temperatura manda en las tres: el ambiente junto a la lata (lejos de disipadores y reguladores), el rizado (que es temperatura disfrazada) y la tensión (las reglas de taller dicen un 80 %; algunos fabricantes la incluyen en su fórmula de vida y otros no). Y dos cautelas: la regla es empírica, y extrapolada a temperaturas bajas da vidas de siglos que nadie ha medido, porque otros mecanismos (el cierre que se endurece, la corrosión de los terminales) acaban mandando; y a las 7000 h el condensador no se rompe, sale de sus criterios. La norma de la ESA, por cierto, ni siquiera incluye los electrolíticos de aluminio entre sus familias de condensadores (sí los de tántalo): no cuenta con ellos para una nave.

## MOSFET: la SOA a la temperatura de verdad

El capítulo 3 de *Electrónica de potencia* enseñó a leer la zona de operación segura (SOA) del IRLZ44N y el 2 imitó su impedancia térmica transitoria con una red de Foster. La figura 8 de su hoja (Infineon, revisión 2.1) tiene líneas para pulsos únicos de 10 µs a 10 ms, **todas con la cápsula a 25 °C y la unión llegando a 175 °C**, y ninguna de continua: un disipador ideal y la unión en su máximo absoluto, que la ECSS limita a 110 °C (el menor entre 110 °C y 175 − 40 °C). Como cada línea es la impedancia térmica en otra forma (I·V·Z_th(t) = T_j − T_c), se puede **recalcular** para la cápsula y el límite de tu montaje:

```python
FOSTER = [(0.05, 30e-6), (0.3, 0.5e-3), (1.05, 10e-3)]   # (K/W, s) del capítulo 2 de Potencia

def zth(t):
    return sum(r * (1 - math.exp(-t / tau)) for r, tau in FOSTER)

def i_soa(v, t, tj, tc):
    """Corriente máxima con v voltios durante un pulso de t segundos (None: continua)."""
    z = 1.4 if t is None else zth(t)
    return (tj - tc) / (z * v)

# La línea de 1 ms de la figura 8 con 55 V (en la gráfica se lee del orden de 8 A):
print(round(i_soa(55, 1e-3, 175, 25), 1))  # => 6.7
# Lo mismo con la cápsula a 80 °C y la unión limitada a 110 °C:
print(round(i_soa(55, 1e-3, 110, 80), 2), round(i_soa(12, None, 110, 80), 2))  # => 1.33 1.79
print(round(i_soa(12, 1e-3, 175, 25) / i_soa(12, 1e-3, 110, 80), 1))  # => 5.0
```

![Gráfica logarítmica de la corriente de drenador, de 0,1 a 1000 A, frente a la tensión drenador-fuente, de 1 a 100 V, para un MOSFET de 55 V. Tres líneas negras, para pulsos de 100 µs, 1 ms y 10 ms con la cápsula a 25 °C y la unión a 175 °C, recortadas arriba a 160 A y a la derecha por una línea vertical discontinua en 55 V. Debajo, tres líneas azules gruesas, paralelas a las negras y unas cinco veces más abajo, para 1 ms, 10 ms y continua con la cápsula a 80 °C y la unión a 110 °C. Una línea horizontal amarilla en 24 A, de 12 V a 1 V, representa un arranque suave de 0,5 ms: queda por debajo de las líneas negras pero cruza las azules.](figures/07-soa-hot-case.svg "La SOA de la hoja y la misma recalculada para una cápsula a 80 °C y una unión limitada a 110 °C: todo cae cinco veces")

La SOA de tu montaje es la de la hoja **dividida por cinco**: 150 K de margen térmico se convierten en 30. Y los 47 A de la primera página (33 A a 100 °C de cápsula) suponen también una cápsula que no tendrás.

Un caso donde esto decide el diseño: el **arranque suave** de una fuente que carga un condensador grande a través de un MOSFET en zona lineal (lo que hace un *hot-swap* o el limitador de entrada de una placa). Si el MOSFET carga 1000 µF hasta 12 V a corriente constante en un tiempo T, la corriente es C·V/T y la tensión en el MOSFET baja de 12 V a cero; la potencia, triangular, empieza en C·V²/T y la energía que disipa es siempre la misma, ½·C·V² = 72 mJ, la tarde lo que tarde. Lo que cambia con T es cómo se reparte esa energía frente a la impedancia térmica. Con la red de Foster como subcircuito, la cápsula a 80 °C (un rearranque tras un corte breve, con el disipador todavía caliente: el peor caso) y tres tiempos de carga:

```spice
Arranque suave: cargar 1000 uF a 12 V a traves de un IRLZ44N, cápsula a 80 C
* Potencia en W como corriente, temperatura en C como tension (capitulo 2 de Potencia)
.param C=1000u V=12 Tc=80
.subckt foster tj tc
R1 tj a 0.05
C1 tj a 600u
R2 a b 0.3
C2 a b 1.667m
R3 b tc 1.05
C3 b tc 9.524m
.ends
.param T1=5m T2=0.5m T3=0.1m
B1 0 tj1 I = time < T1 ? (C*V/T1)*V*(1-time/T1) : 0
B2 0 tj2 I = time < T2 ? (C*V/T2)*V*(1-time/T2) : 0
B3 0 tj3 I = time < T3 ? (C*V/T3)*V*(1-time/T3) : 0
X1 tj1 tc foster
X2 tj2 tc foster
X3 tj3 tc foster
Vc tc 0 {Tc}
.control
tran 1u 20m 0 1u uic
meas tran pico5 max v(tj1)
meas tran pico05 max v(tj2)
meas tran pico01 max v(tj3)
meas tran energia integ i(Vc)
let julios = energia/3
print pico5  $ => 91,1 V
print pico05  $ => 119 V
print pico01  $ => 158 V
print julios  $ => 72 m
.endc
.end
```

La energía es la misma en los tres casos (`julios`, el promedio de los tres: 72 mJ, aunque ngspice le ponga unidades de corriente). Pero la unión llega a 91 °C si la carga dura 5 ms, a 119 °C si dura 0,5 ms y a 158 °C si dura 0,1 ms. Las tres «cumplen la SOA» de la figura 8, porque no llegan a 175 °C (la de 0,1 ms pide 120 A, por debajo de los 160 A pulsados). Con el límite de 110 °C solo cumple la de 5 ms, y la de 0,1 ms pide además más de tres veces la corriente que admite la ECSS (el 75 % de 47 A). El arranque lento cuesta unos milisegundos y deja 19 °C de margen; el rápido funciona en la mesa, en frío, y gasta el margen en cada arranque en caliente.

La fila de la tensión, V_DS al 80 % (44 V para un MOSFET de 55 V), parece que sobra en una línea de 12 V, pero está para los picos que no ves con el multímetro: el corte de una carga inductiva (capítulo 10 de *Electrónica de potencia*) o los transitorios de una batería de coche (capítulo 8).

## Conectores: la corriente es calor en un punto

La resistencia de un contacto es la de los pocos puntos microscópicos donde las superficies se tocan, y allí se concentra todo el calor I²·R. Si el contacto se oxida o se afloja con las vibraciones (el *fretting* del capítulo 3), su resistencia sube, se calienta más y se oxida más deprisa: otra realimentación positiva. La hoja de un conector da su corriente nominal para un calibre de cable: el XH de JST, por ejemplo, 3 A con cable AWG 22, y un rango de −25 a +85 °C. La ficha no aclara si ese rango incluye el calentamiento propio; cuando no lo dice, supón que sí, y entonces el conector a 3 A en una caja a 60 °C ya está cerca de su máximo.

```python
r_contacto = 0.010                 # Ω: un contacto en buen estado (supuesto: mira la ficha)
for i in (1.5, 3.0):
    print(i, "A:", round(1000 * i ** 2 * r_contacto), "mW nuevo,",
          round(1000 * i ** 2 * 4 * r_contacto), "mW con la resistencia multiplicada por 4")
print(round(85 - 30), "°C como mucho en el conector, según la ECSS")  # => 55 °C como mucho en el conector, según la ECSS
```

```text
1.5 A: 22 mW nuevo, 90 mW con la resistencia multiplicada por 4
3.0 A: 90 mW nuevo, 360 mW con la resistencia multiplicada por 4
```

Al 50 % de su corriente, un contacto envejecido disipa lo mismo que uno nuevo a plena carga: el margen es para cuando se degrade. La temperatura, 30 °C por debajo del máximo, porque el muelle del contacto se relaja con el calor. Y dos pines en paralelo no son «2 × 3 A»: el de menor resistencia se lleva más corriente y se calienta más.

## Cuándo el margen se vuelve en contra

El *derating* no es «cuanto más, mejor». Cada margen cuesta, y a veces empeora el diseño:

- **Un MOSFET de más tensión** tiene más resistencia por unidad de silicio (la región de deriva más gruesa, capítulo 3 de *Electrónica de potencia*): para la misma R_DS(on) necesitas un chip mayor, con más carga de puerta y más pérdidas de conmutación. Cambiar uno de 55 V por uno de 200 V «por margen» puede calentarlo más.
- **Un electrolítico de más tensión** del mismo tamaño tiene menos capacidad, y en el mismo espacio a menudo más ESR: más rizado sobre él y más calentamiento.
- **Un cerámico de más tensión** en el mismo encapsulado no siempre pierde menos capacidad con la tensión: depende de cómo esté hecho por dentro. Hay que mirar la curva.
- **Margen sobre margen**: el del proveedor, el tuyo y el del cliente, multiplicados, dan una pieza tres veces mayor de lo necesario.

Un margen sin un mecanismo detrás es superstición. La pregunta correcta no es «¿cuánto margen pongo?», sino «¿qué se gasta en esta pieza, con qué esfuerzo y cuánto tiene que durar?».

## En la mesa

Comprueba la resistencia térmica de una resistencia de película de tamaño 0207 (las de 0,6 W en modo potencia, o cualquier «1/4 W» de película metálica de ese tamaño, unos 6 mm de cuerpo). Usa una de 100 Ω, sujeta en el aire por sus patillas a una regleta o a unas pinzas, lejos de la mesa, y alimenta con una fuente de laboratorio de baja tensión. Pega la punta de un termopar al centro del cuerpo con un poco de cinta de poliimida y espera dos minutos en cada punto, hasta que la lectura deje de subir. **Cuidado**: a 0,6 W la superficie pasa de 100 °C; no la toques hasta que se enfríe.

```python
R = 100
for v in (3.87, 5.48, 7.75):
    p = v ** 2 / R
    print(f"{v} V: {p:.2f} W, sube {p * R_TERMICA:.0f} K")
```

```text
3.87 V: 0.15 W, sube 21 K
5.48 V: 0.30 W, sube 43 K
7.75 V: 0.60 W, sube 85 K
```

Las subidas esperadas salen de la curva de la hoja de Vishay (unos 142 K/W) y son para una pieza de esa serie colgada en el aire en calma. Con otra marca, otras patillas o soldada a una placa con cobre, la resistencia térmica cambia: ±30 % es un margen razonable. Lo que debe salir en cualquier caso es una **recta**: la subida proporcional a la potencia. Si la tuya da otra pendiente, ya tienes la resistencia térmica de tu montaje, y con ella tu propia curva de *derating*.

Si tienes osciloscopio, una segunda práctica muestra la curva del cerámico. Carga un X5R de 10 µF y 6,3 V en 0603 (o el que tengas, buscando su curva en la web del fabricante) desde 5 V a través de 10 kΩ, con un pulsador o con el generador en onda cuadrada lenta de 0 a 5 V, y mide el tiempo hasta 3,16 V (el 63 %). Con 10 µF ideales sería la constante de tiempo, 100 ms. Pero la capacidad baja según sube la tensión:

```python
def t63(v_fuente, r, c_nominal, con_curva=True, dt=1e-5):
    """Tiempo de carga hasta el 63 % integrando dV/dt = (Vf − V)/(R·C(V))."""
    v = t = 0.0
    while v < 0.632 * v_fuente:
        c = c_nominal * (factor_tension(v) if con_curva else 1)
        v += (v_fuente - v) / (r * c) * dt
        t += dt
    return t

ideal, real = t63(5, 10e3, 10e-6, con_curva=False), t63(5, 10e3, 10e-6)
print(round(1000 * ideal), "ms", round(1000 * real), "ms")  # => 100 ms 73 ms
```

Esperas unos 73 ms, con la tolerancia del ±20 % del condensador encima (de 58 a 88 ms). Un electrolítico de la misma capacidad daría la constante de tiempo completa.

## Avería

Un termostato de caldera vuelve del campo tras catorce meses: la lectura de temperatura se ha ido desviando hasta marcar 1,5 °C de más. En la placa, el divisor que alimenta la referencia de 2,5 V del ADC lleva una resistencia de 330 Ω de película metálica de tamaño 0207, en modo estándar de 0,4 W según la lista de materiales. Disipa 0,33 W, «por debajo de su nominal». El FR-4 alrededor está ligeramente oscurecido y la resistencia, que medía 330,0 Ω al fabricarse, mide ahora 334,6 Ω. La resistencia está a un centímetro del regulador lineal, que tiene su lengüeta a 90 °C; el aire de la caja, a 65 °C según la prueba térmica del prototipo.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La resistencia ha derivado un 1,4 % (4,6/330), casi seis veces lo que permite su hoja tras 1000 h en modo estándar a plena carga (0,25 %) y por encima de lo que da para 8000 h (0,5 %). No es mala suerte: está fuera de su curva. Lo que la calienta no es el aire de la caja, sino el regulador de al lado; supón que el aire junto a ella está a 85 °C. A esa temperatura, el modo estándar admite (125 − 85)/55 · 0,4 = 0,29 W, y le piden 0,33. Y la película queda a 85 + 0,33 · 137,5 ≈ 130 °C (la resistencia térmica del modo estándar, 55 K en 0,4 W), por encima de los 125 °C del modo estándar. Con 0,33 W en modo potencia tampoco iría sobrada: estaría dentro de su curva (admite 0,49 W a 85 °C), pero la deriva de ese modo es el doble. El FR-4 oscurecido confirma que ha pasado mucho tiempo por encima de 100 °C.

El error fue comparar la potencia con el nominal sin mirar la curva ni el ambiente local. Las soluciones, de mejor a peor: no disipar ahí (un divisor de valores más altos), alejarla del regulador o usar una 0414 de 1 W a un tercio. Con la regla de la ECSS (el 50 % hasta 70 °C, cero a 125 °C), a 85 °C la 0207 de 0,4 W solo admitiría 0,15 W: la tabla habría señalado el problema antes de fabricar.
</details>

## Resumen

- Un fallo es el solape entre la distribución del esfuerzo y la de la resistencia de las piezas. El margen trabaja en las colas: bajarlo un poco reduce los fallos muchísimo, y el envejecimiento se lo come con los años.
- Una tabla de *derating* fija la relación de carga máxima por familia y parámetro. Las de referencia son espaciales (NASA PD-ED-1201, ECSS-Q-ST-30-11C Rev.2): copia el método, un margen por mecanismo sobre el peor caso, no necesariamente los números.
- Una resistencia aguanta una temperatura de película, no unos vatios: la curva baja desde 70 °C; más temperatura es más deriva (la vida funcional), y por encima de la resistencia crítica manda la tensión.
- Un cerámico de clase 2 pierde capacidad con la tensión (el 10 µF de 6,3 V se queda en 3,1 µF a 5 V) y su dieléctrico envejece con el campo: el 60 % de la tensión y la curva del fabricante.
- La vida de un electrolítico es la temperatura de su núcleo: ambiente más rizado. Su *endurance* es un criterio de final de vida a 105 °C, no un fallo.
- La SOA de la hoja supone la cápsula a 25 °C y la unión a 175 °C; recalculada para tu cápsula y tu límite, cae cinco veces. La energía de un arranque suave es fija; su duración decide la temperatura de la unión.
- La corriente de un conector es calor en un punto que empeora al envejecer: al 50 % y lejos de su temperatura máxima.
- Un margen sin un mecanismo detrás es superstición, y algunos márgenes empeoran el diseño.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La curva del fabricante de la resistencia 0207 llega a cero a 155 °C y la de la ECSS a 125 °C, empezando en el 50 %. ¿Qué protege cada una?</summary>

La del fabricante (modo potencia) garantiza que la película no pase de 155 °C, su máximo, con una deriva de hasta un 1 % en 8000 h: es el límite de la pieza. La de la ECSS limita la película mucho más abajo: con el 50 % de 0,6 W a 70 °C, la película queda a 70 + 0,3 · 142 ≈ 113 °C, y la recta hasta cero a 125 °C la mantiene por debajo de unos 125 °C en todo el rango. Protege la estabilidad del valor (la deriva crece con la temperatura de la película, como muestran las dos filas de la hoja) y la soldadura, que hereda esa temperatura por los terminales. Una protege la pieza; la otra, la función del circuito durante quince años.
</details>

<details class="ej" markdown="1">
<summary>2. Un regulador de 5 V pide al menos 4 µF efectivos en su salida para ser estable, de −20 a 70 °C. ¿Sirve el GRM188R60J106ME47? ¿Y dos en paralelo?</summary>

A 5 V, su curva deja el 31 % de la capacidad: 3,1 µF nominales. Con la tolerancia del −20 % y la pérdida con la temperatura (la curva «C-Temp» de la hoja, que a 70 °C ronda el −5 % y en frío algo menos), el peor caso es 10 · 0,80 · 0,31 · 0,95 ≈ 2,4 µF. No sirve. Dos en paralelo darían unos 4,7 µF en el peor caso: cumplirían el mínimo, pero con 5 V en un condensador de 6,3 V están al 79 % de su tensión, lejos del 60 % de la ECSS y del 80 % de las reglas de taller, y sin margen para el envejecimiento de su capacidad. Lo razonable es buscar uno de 10 o 16 V en 0805 o mayor y mirar su curva a 5 V en la herramienta del fabricante.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un diseño hecho con ayuda de una IA: «IRLZ44N para una carga de 10 A en continua, sin disipador: la hoja da 47 A, margen de 4,7×». ¿Qué le dices?</summary>

Que los 47 A son a 25 °C de cápsula con un disipador ideal; sin disipador manda la resistencia unión-ambiente, 62 °C/W. Con 10 A y 25 mΩ (el máximo a 5 V de puerta) son 2,5 W y 155 °C de subida, y como la R_DS(on) crece con la temperatura (capítulo 2 de *Electrónica de potencia*), la cuenta no converge: deriva térmica. Con la regla de la ECSS (unión a 110 °C) y 40 °C dentro de la caja, sin disipador solo puedes disipar (110 − 40)/62 ≈ 1,1 W; con la R_DS(on) caliente (unas 1,5 veces a 100 °C, 37 mΩ), eso son unos 5,5 A. Para 10 A hace falta disipador (o un MOSFET de menos resistencia en un encapsulado que suelte el calor por la placa, capítulo 19 de *Diseño de placas*), y el margen se calcula en temperatura de unión, no en amperios de la primera página.
</details>
