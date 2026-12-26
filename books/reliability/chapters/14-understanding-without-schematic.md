# Entender un aparato sin esquema

En los capítulos anteriores siempre había un esquema: el de la placa del ATmega, el del buck, el de la fuente regulada. Con un aparato comprado casi nunca lo hay. El fabricante no lo publica, la placa no trae documentación y los chips llevan códigos de tres letras que no se parecen a ninguna referencia. Y sin esquema, el método del capítulo 12 se queda cojo: no puedes predecir qué debería medir un punto si no sabes qué hay en él.

La buena noticia es que no hace falta el esquema de todo el aparato, sino el del **bloque** donde está la avería, y que los bloques se repiten: un regulador se parece a todos los reguladores, un convertidor conmutado tiene siempre su bobina y su diodo, un microcontrolador tiene siempre su desacoplo y su reloj. Este capítulo enseña a leer una placa desconocida: seguir sus pistas sin perderte, descifrar los códigos de los componentes SMD (y por qué el de un transistor no basta para saber qué es), reconstruir el esquema de un bloque a partir de medidas y reconocer los bloques típicos de un vistazo. Todo sobre aparatos de baja tensión: de pilas, de USB o detrás de un adaptador homologado.

## Antes de tocar: fotos y orientación

La primera herramienta es la cámara. Antes de desmontar nada y antes de medir:

- **Fotos de las dos caras**, de frente, con buena luz y a la máxima resolución, con algo de tamaño conocido al lado (una regla). En la pantalla del ordenador, una foto se puede ampliar mucho más que lo que da la lupa y se puede volver a ella cuando ya hayas movido algo.
- **La cara de abajo, en espejo.** Si inviertes horizontalmente la foto de la cara inferior y la superpones con transparencia a la superior, las vías y los pads de los componentes de agujero pasante coinciden, y puedes seguir una pista que cambia de cara sin dar la vuelta a la placa.
- **Luz por detrás.** En una placa de dos capas de FR-4 fino, una linterna potente detrás de la placa deja ver las pistas a través del laminado donde no hay plano de cobre. En una multicapa no sirve: los planos interiores lo tapan todo.
- **Conectores y orientaciones**: qué cable va a qué patilla, en qué sentido están los diodos, los electrolíticos y los chips. Es lo que más cuesta reconstruir si lo olvidas.

Con las fotos, lo primero que se busca es la **masa**: suele ser la superficie de cobre más grande, la que llega a la carcasa metálica de los conectores USB, al negativo de los electrolíticos (marcado con una franja) y a la patilla de masa de los reguladores. Después, los **raíles de alimentación**: se siguen desde el conector de entrada hasta el primer regulador, y desde su salida hasta todo lo que alimenta. Con la masa y los raíles localizados, cada componente ya tiene dos de sus patas explicadas.

## Seguir pistas con el polímetro

Las pistas que se ven no bastan: pasan por debajo de los chips, cambian de cara por vías y desaparecen en las capas interiores. Para saber qué está conectado con qué, el polímetro en modo **continuidad**, con la placa **sin alimentar** y con los condensadores grandes descargados (capítulo 13).

El pitido de continuidad tiene una trampa: suena por debajo de un umbral de resistencia que depende del aparato (del orden de decenas de ohmios), así que no distingue una pista de una resistencia de bajo valor, de una bobina o de un fusible. Y un condensador descargado pita un instante mientras se carga. Ante la duda, se mira el valor en ohmios: una pista da décimas de ohmio, como mucho.

Lo que se obtiene así es una lista de parejas de pads unidos. Ordenarla a mano en redes (todos los pads que están al mismo potencial) es tedioso y es fácil equivocarse; es exactamente lo que resuelve la estructura de **unión y búsqueda** (*union-find*): cada pad empieza en su propio grupo, y cada pitido une dos grupos. Con las medidas de un bloque de una placa desconocida, apuntadas en ohmios y descartando lo que pasa de 1 Ω:

```python
lecturas = [                                 # (pad, pad, ohmios leídos)
    ("J1.1", "C1.1", 0.2), ("C1.1", "U1.3", 0.3), ("J1.2", "C1.2", 0.1),
    ("C1.2", "R2.2", 0.2), ("U1.2", "C2.1", 0.2), ("U1.4", "U1.2", 0.1),
    ("C2.1", "R1.1", 0.3), ("R1.2", "U1.1", 0.2), ("U1.1", "R2.1", 0.2),
    ("C2.2", "J1.2", 0.2), ("R1.1", "R1.2", 120.0), ("R2.1", "R2.2", 196.0),
]
padre = {}

def raiz(pad):
    padre.setdefault(pad, pad)
    while padre[pad] != pad:
        padre[pad] = padre[padre[pad]]       # acorta el camino para la próxima vez
        pad = padre[pad]
    return pad

for a, b, ohmios in lecturas:
    raiz(a)
    raiz(b)
    if ohmios < 1.0:                         # una pista; lo demás es un componente
        padre[raiz(a)] = raiz(b)

redes = {}
for pad in padre:
    redes.setdefault(raiz(pad), []).append(pad)
for red in sorted(sorted(r) for r in redes.values()):
    print(red)
```

```text
['C1.1', 'J1.1', 'U1.3']
['C1.2', 'C2.2', 'J1.2', 'R2.2']
['C2.1', 'R1.1', 'U1.2', 'U1.4']
['R1.2', 'R2.1', 'U1.1']
```

Cuatro redes. Con el conector J1 como entrada, la primera es la alimentación de entrada (J1.1, C1 y la patilla 3 de U1); la segunda, la masa (J1.2, C1, C2 y R2); la tercera une la patilla 2 y la pestaña (la 4) de U1 con C2 y R1, y la cuarta une el otro extremo de R1 con R2 y la patilla 1 de U1. Las lecturas de 120 y 196 Ω no se han unido: son componentes entre redes, no pistas. Antes de saber qué es U1 ya se intuye un regulador ajustable con su divisor; falta identificar las piezas.

## Los códigos de las resistencias

Las resistencias SMD llevan, si su tamaño lo permite, su valor escrito con uno de estos sistemas. Según la hoja de datos de las resistencias de película gruesa CR de Bourns (y la nota técnica TN004 de TT Electronics, que da las mismas reglas):

- **Tres cifras** (valores de la serie E24, tolerancias del 2 % o 5 %): las dos primeras son el valor y la tercera, el número de ceros. `103` = 10 000 Ω = 10 kΩ; `472` = 4,7 kΩ; `100` = 10 Ω (y no 100 Ω: es un error clásico).
- **Cuatro cifras** (serie E96, del 1 %): tres cifras de valor y una de ceros. `4422` = 44,2 kΩ; `1000` = 100 Ω.
- **La letra R** hace de coma decimal: `4R7` = 4,7 Ω; `24R3` = 24,3 Ω; `R100` = 0,1 Ω, típico de las resistencias de medida de corriente.
- **EIA-96** (serie E96 en encapsulados pequeños, como el 0603, donde no caben cuatro cifras): dos cifras y una letra. Las dos cifras son la **posición** del valor en la serie E96, del 01 (100) al 96 (976), y la letra, el multiplicador. `10C` = 124 × 100 = 12,4 kΩ, el ejemplo de la propia hoja de Bourns.

Las letras multiplicadoras de EIA-96 tienen una sorpresa: no todos los fabricantes usan las mismas. Bourns da A = ×1, B = ×10, C = ×100, D = ×1000, E = ×10⁴, F = ×10⁵, X = ×0,1, Y = ×0,01 y Z = ×0,001. La nota TN004 de TT Electronics admite además R como ×0,1 (junto con X), S como ×0,01 (junto con Y) y H como ×10 (junto con B), mientras que en la tabla de Bourns H es ×10⁷. Con A a F, X, Y y Z no hay duda; con R, S o H, hay que saber de qué fabricante es la resistencia o confirmar con el óhmetro.

La serie E96 son 96 valores por década repartidos de forma geométrica: el k-ésimo es `10^(k/96)`, redondeado a tres cifras. Un decodificador con todo lo anterior, comprobado contra la tabla de Bourns en unos cuantos puntos:

```python
E96 = [round(100 * 10 ** (k / 96)) for k in range(96)]
MULTIPLICADOR = {"Z": 0.001, "Y": 0.01, "X": 0.1, "A": 1, "B": 10, "C": 100,
                 "D": 1e3, "E": 1e4, "F": 1e5}

def decodificar(codigo):
    """Valor en ohmios de una resistencia SMD a partir de su marca."""
    if "R" in codigo and codigo.replace("R", "").isdigit():
        return float(codigo.replace("R", "."))
    if codigo.isdigit() and len(codigo) in (3, 4):
        return int(codigo[:-1]) * 10 ** int(codigo[-1])
    if len(codigo) == 3 and codigo[:2].isdigit() and codigo[2] in MULTIPLICADOR:
        return E96[int(codigo[:2]) - 1] * MULTIPLICADOR[codigo[2]]
    raise ValueError(f"código desconocido o ambiguo: {codigo}")

print([E96[n - 1] for n in (1, 24, 49, 50, 68, 96)])  # => [100, 174, 316, 324, 499, 976]
for codigo in ("103", "100", "4422", "4R7", "R100", "10C", "29A", "01X"):
    print(codigo, decodificar(codigo))
```

```text
103 10000
100 10
4422 44200
4R7 4.7
R100 0.1
10C 12400
29A 196
01X 10.0
```

Tres advertencias de la mesa:

- **No todo lleva marca.** Según la misma hoja de Bourns, sus resistencias 01005, 0201 y 0402 no van marcadas, y los condensadores cerámicos (MLCC) no llevan marca casi nunca. Su valor solo se puede medir, y fuera del circuito o con las precauciones del capítulo 15.
- **Una resistencia puede leerse al revés.** `601` girado 180° parece `109`. En la duda, el óhmetro: dentro del circuito da un valor igual o menor que el real (por lo que haya en paralelo, capítulo 15), nunca mayor.
- **La marca no dice la tolerancia**, como recuerda la nota de TT Electronics. Que lleve cuatro cifras o un código EIA-96 sugiere un 1 %, pero no lo garantiza.

![Dibujo de cinco resistencias SMD vistas desde arriba, cada una con su marca y su valor descifrado debajo. Una 1206 marcada 103: tres cifras, 10 y tres ceros, 10 kΩ. Una 0805 marcada 4422: cuatro cifras, 442 y dos ceros, 44,2 kΩ. Una 1206 marcada R100: la R es la coma, 0,1 Ω, una resistencia de medida de corriente. Una 0603 marcada 29A: código EIA-96, la posición 29 de la serie E96 es 196 y la A multiplica por 1, 196 Ω. Una 0603 marcada 10C: posición 10, 124, por 100, 12,4 kΩ. Debajo, una 0402 sin ninguna marca y un MLCC sin marca, con la nota «sin marca: solo se puede medir».](figures/14-smd-markings.svg "Los códigos de las resistencias SMD: tres cifras, cuatro cifras, la R como coma y EIA-96")

## Los códigos de los semiconductores

Con los diodos, los transistores y los chips pequeños las cosas se complican. Un SOT-23 mide 2,9 × 1,3 mm y no cabe «MMBT3904» en su lomo: cabe un código de dos o tres caracteres (más, a veces, uno de fecha). Y ese código **lo asigna cada fabricante a su manera**, sin ninguna norma común. Algunos ejemplos comprobados en sus hojas de datos:

| Marca en el encapsulado | Componente | Fabricante (hoja de datos) |
|---|---|---|
| `1AM` | MMBT3904, NPN de 40 V | onsemi (MMBT3904LT1/D) |
| `1A` | BC846A, NPN de 65 V | onsemi (BC846ALT1/D) |
| `1A` | FMMT3904, NPN de 40 V | Zetex, hoy Diodes Inc. (FMMT3903, pieza obsoleta) |
| `K1N` | MMBT3904, NPN de 40 V | Diodes Inc. (DS30036) |
| `K1Q` | BC846A y también BC847A | Diodes Inc. (DS11108) |
| `2A` | MMBT3906, PNP de 40 V | onsemi (MMBT3906LT1/D) |
| `T4` | 1N4148W y también BAV16W, diodos de señal | Diodes Inc. (DS30086) |

El mismo transistor lleva `1AM` si es de onsemi y `K1N` si es de Diodes; `1A` es un BC846A de onsemi o un FMMT3904 de Zetex, dos transistores distintos; y un mismo fabricante pone `K1Q` a dos referencias diferentes. Además, la letra de fecha que algunos fabricantes añaden detrás (la `M` de onsemi, por ejemplo) hace que `1A` seguido de una fecha `M` se lea igual que `1AM`. Un código de semiconductor **no identifica la pieza**: identifica una lista de candidatas.

El método para acortar esa lista:

1. **Código más encapsulado.** Los catálogos de códigos SMD (los hay en libro y en la web) se consultan por las dos cosas a la vez: `1A` en SOT-23 da una lista corta; `1A` sin más, una enorme. El número de patas y su disposición también cuentan: SOT-23 de 3 patas, SOT-23-5, SOT-23-6 y SC-70 son encapsulados distintos.
2. **El logotipo o el estilo de la marca**, si lo hay, señala al fabricante y descarta las demás filas.
3. **Medir.** La prueba de diodo (capítulo 15) entre las patas distingue sin desoldar un NPN de un PNP, de un MOSFET o de un par de diodos.
4. **El contexto del circuito.** Un SOT-23 que recibe la base desde un microcontrolador a través de 1 kΩ y tiene un relé en el colector es un transistor de conmutación de señal pequeña, sea cual sea su código exacto; un SOT-23 de 5 patas con un condensador en la entrada y otro en la salida, junto a un conector de batería, es probablemente un regulador. Para repararlo no siempre hace falta la referencia exacta: hace falta una pieza que cumpla lo que el circuito le pide (capítulo 24).

Los chips más grandes (SOIC, QFN, TQFP) sí suelen llevar la referencia completa o casi, más un código de lote y de fecha. Aun así, muchos fabricantes de chips de bajo coste usan rótulos internos o borran la marca, y ahí solo queda el método del contexto.

## Reconstruir el esquema de un bloque

Vuelve a las cuatro redes del apartado de las pistas. Con la lupa: U1 es un SOT-223 (tres patas y una pestaña) cuyo rótulo, buscado con su encapsulado, apunta a un regulador lineal ajustable de la familia 1117; C1 y C2 son MLCC sin marca; R1 lleva `121` y R2, `29A`. Según la hoja de datos del LM1117 de Texas Instruments (SNOS412), en SOT-223 la patilla 1 es ADJ/GND, la 2 es VOUT, la 3 es VIN y la pestaña también es VOUT. Las redes encajan: la entrada (J1.1, C1) va a VIN; la salida (patilla 2 y pestaña) va a C2 y a R1; R1 vuelve a ADJ, y de ADJ, R2 va a masa. Es el regulador ajustable de libro.

![Esquema eléctrico reconstruido del bloque. El conector J1, a la izquierda, da +5 V desde el USB en su patilla 1 y masa en la 2. Los 5 V llegan a la patilla 3 (VIN) del regulador U1, de la familia 1117 ajustable, en SOT-223, con el condensador C1 a masa en la entrada. La patilla 2 (VOUT) y la pestaña (patilla 4) son la salida; de la salida baja R1, marcada 121 (120 Ω), hasta la patilla 1 (ADJ), y de ADJ, R2, marcada 29A (196 Ω), hasta masa; más a la derecha, C2 va de la salida a masa. Una nota entre U1 y R1 indica que entre VOUT y ADJ el regulador mantiene 1,25 V. La salida, +3,3 V, sale por la derecha.](figures/14-ldo-reconstructed.svg "El bloque reconstruido: un regulador ajustable de 5 a 3,3 V con su divisor")

Con el esquema, la hoja de datos da la tensión que **debería** haber, que es lo que el método del capítulo 12 necesita para predecir. El regulador mantiene `V_REF` entre VOUT y ADJ, y la hoja de TI da la fórmula de la versión ajustable, `V_OUT = V_REF·(1 + R2/R1) + I_ADJ·R2`, con V_REF entre 1,238 y 1,262 V (1,25 V típica) a 25 °C, entre 1,225 y 1,27 V en todo el margen de corriente y de 0 a 125 °C, y una corriente de la patilla ADJ de 60 µA típica y 120 µA como máximo (la hoja no da mínimo). Con 120 Ω del 5 % y 196 Ω del 1 %:

```python
def v_salida(v_ref, i_adj, r1, r2):
    return v_ref * (1 + r2 / r1) + i_adj * r2

R1, R2 = 120, 196                            # 121 y 29A
print(round(v_salida(1.25, 60e-6, R1, R2), 3))  # => 3.303
minima = v_salida(1.225, 0.0, R1 * 1.05, R2 * 0.99)
maxima = v_salida(1.27, 120e-6, R1 * 0.95, R2 * 1.01)
print(round(minima, 3), round(maxima, 3))  # => 3.112 3.499
print(round(5.0 - 1.2, 1))  # => 3.8
```

3,30 V típicos, entre 3,11 y 3,50 V en el peor caso (capítulo 6). La última línea es el otro dato que importa: la hoja da una caída mínima entre entrada y salida (*dropout*) de 1,2 V típica con 800 mA, así que desde los 5 V del USB la salida no podría pasar de unos 3,8 V. Si un día mides esa tensión en la salida, el regulador ya no regula: está saturado, conduciendo todo lo que puede, y la avería está en su divisor.

La reconstrucción se confirma con una medida, que es la mejor prueba de que has entendido el bloque: alimenta con la fuente con límite de corriente y mide **entre VOUT y ADJ**. Si es el chip que crees, ahí habrá 1,25 V aunque la salida esté mal; si no, era otra cosa.

## Reconocer bloques típicos

Con práctica, la mayoría de los bloques se reconocen de un vistazo, por su forma en la placa más que por los códigos de los chips:

- **Regulador lineal**: un chip de tres patas (SOT-223, SOT-23, DPAK, TO-220) o de cinco (SOT-23-5, con una patilla de habilitación), con un condensador en la entrada y otro en la salida, a veces con un divisor si es ajustable, y cobre alrededor para disipar (el capítulo 5 de *Electrónica de potencia* explica por qué se calienta).
- **Convertidor conmutado (buck)**: una **bobina** grande, casi siempre negra y cuadrada, un chip con una patilla que va a ella (el nodo de conmutación, con una superficie de cobre generosa y corta), un diodo Schottky o un segundo MOSFET hacia masa, condensadores grandes a la entrada y a la salida, y un divisor de dos resistencias desde la salida hasta una patilla de realimentación (FB). Un truco: con el convertidor funcionando, la tensión de la patilla FB **es** la referencia interna del chip (el lazo la mantiene, como en el LM1117 se mantiene VOUT − ADJ). Si mides 0,6 V, 0,8 V o 1,25 V, valores habituales de distintas familias, sabes cuál es la referencia y, con el divisor, la tensión de salida de diseño. El capítulo 12 de *Electrónica de potencia* explica el buck por dentro.
- **Cargador de una celda de litio**: un chip pequeño (SOT-23-5, SOP-8 con pad térmico) junto al conector USB y al conector de la batería, con una resistencia en una patilla de programación que fija la corriente de carga (cuánta, lo dice la fórmula de la hoja de datos de ese chip) y uno o dos LED de estado. Muchas placas añaden al lado un chip de protección de la celda con un MOSFET doble. Las celdas no se abren, no se cortocircuitan y no se sueldan directamente; una batería hinchada no se carga, se lleva a reciclar (capítulo 18).
- **Driver de motor**: cuatro MOSFET en puente H o un chip con un gran pad térmico, con salidas que van a un conector de dos hilos, condensadores grandes en la alimentación y, a menudo, una resistencia de medida de bajo valor marcada con la R como coma (`R100`, `R050`) entre el puente y masa (capítulo 9 de *Electrónica de potencia*).
- **Microcontrolador**: el chip con más patas, con un condensador pequeño pegado a cada pareja de patillas de alimentación (eso las identifica aunque no tengas la hoja), un cristal (una cápsula metálica con la frecuencia escrita, por ejemplo `16.000`) entre dos patillas, con un condensador pequeño a masa en cada una; una resistencia y un condensador en la patilla de reset; y un conector o unos pads de programación (ISP de 2 × 3, SWD, o una hilera de pads de prueba).

![Vista de la cara superior de la placa con ATmega328P de Diseño de placas, leída de su archivo de KiCad, con siete zonas numeradas. 1, a la izquierda: el conector USB-C J1 con las resistencias R1 y R2 de 5,1 kΩ de CC, la entrada de alimentación. 2: el conversor USB-serie U2, un SOIC-16 con su condensador de 100 nF. 3, en el centro: el microcontrolador U1, un TQFP-32, con los condensadores de 100 nF C7 y C8 pegados a sus patillas de alimentación. 4: el cristal Y1 de 16 MHz con sus dos condensadores de 15 pF, C5 y C6, junto a las patillas XTAL. 5, arriba: el reset, con R3 de 10 kΩ, el diodo D1 y el condensador C4 desde DTR. 6, a la derecha: el conector ISP J2 de 2×3 y, debajo, el LED D2 con su resistencia R5. 7, arriba a la derecha: el filtro de AVCC, con la bobina L1, la resistencia R4 de 10 Ω y los condensadores C9 y C10.](figures/14-recognize-blocks.svg "Los bloques típicos de un microcontrolador, reconocidos en la placa del ATmega")

## En la mesa

Necesitas un aparato viejo de **baja tensión** que puedas abrir: algo alimentado por USB o por pilas (una lámpara USB, un ventilador de mano, un concentrador USB, un juguete), nunca algo que se enchufe a la red. Si tiene una batería de litio, desconéctala antes de nada por su conector, sin cortar cables ni tocar la celda, y apártala. Además: el polímetro, una lupa o el móvil con buena cámara, y la fuente de laboratorio con límite de corriente.

1. Fotografía las dos caras y localiza la masa y el raíl de entrada siguiendo el conector.
2. Identifica el bloque de alimentación (el primer regulador o convertidor después del conector) y apunta el código y el encapsulado de cada componente. Descifra las resistencias.
3. Con el polímetro en continuidad, sin alimentar, mide las uniones del bloque y apúntalas en ohmios. Construye las redes con el programa de *union-find* del capítulo y dibuja el esquema.
4. Busca el chip por código más encapsulado y, con su hoja de datos, predice la tensión de salida y la de su patilla de referencia (ADJ o FB).
5. Alimenta el aparato por su entrada con la fuente a su tensión nominal y un límite algo por encima de su consumo previsto (empieza bajo, 100 mA). Mide y compara con tu predicción.

Lo que debes ver: una salida dentro del margen que calculaste con las tolerancias, y la tensión de referencia (1,25 V entre VOUT y ADJ en un regulador de la familia 1117; la de la hoja de datos del chip en la patilla FB de un convertidor). Si coincide, tu esquema es correcto; si no, revisa las redes antes de dudar del chip.

## Avería

Un aparato USB con el bloque de 3,3 V reconstruido en este capítulo (5 V de entrada, regulador ajustable de la familia 1117, R1 = 120 Ω, R2 = 196 Ω) volvió de una reparación anterior en la que se cambió R2, que estaba agrietada. Ahora el microcontrolador se calienta y a veces se cuelga. Mides con la fuente de laboratorio a 5 V:

- Salida del regulador: 3,8 V, y baja a 3,6 V si bajas la entrada a 4,8 V.
- Entre VOUT y ADJ: unos 3,7 V.
- La R2 nueva es una 0603 marcada `196`.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La salida sigue a la entrada con una caída fija de unos 1,2 V: el regulador está en *dropout*, conduciendo todo lo que puede, y no regula. Y entre VOUT y ADJ no hay 1,25 V, como mantendría un regulador que regula, sino casi toda la salida: casi no circula corriente por el divisor y ADJ está casi a masa.

La razón está en la marca. `196` en el sistema de tres cifras son 19 y seis ceros: 19 MΩ, no 196 Ω. Quien hizo la reparación leyó «196» como el valor en ohmios. La R2 correcta, 196 Ω del 1 %, se marca `1960` con cuatro cifras o `29A` en EIA-96, que es lo que llevaba la original:

```python
def v_salida(v_ref, i_adj, r1, r2):
    return v_ref * (1 + r2 / r1) + i_adj * r2

print(19 * 10 ** 6)  # => 19000000
print(round(v_salida(1.25, 60e-6, 120, 19e6)))  # => 199058
```

Con 19 MΩ, la fórmula pediría casi 200 kV: el regulador hace lo único que puede, saturarse, y la salida queda en la entrada menos su caída mínima. 3,8 V en un microcontrolador de 3,3 V pueden estar por encima de su máximo absoluto (depende del chip: mira su hoja de datos) y explican el calentamiento y los cuelgues. Antes de devolverle los 3,3 V, comprueba que el microcontrolador no ha quedado dañado (su consumo con 3,3 V comparado con el de una unidad buena, capítulo 15).

La reparación es una resistencia de 196 Ω del 1 % (o 200 Ω del 1 %, que da 3,35 V típicos). La lección, para el cuaderno del capítulo 12: medir siempre la pieza nueva con el óhmetro antes de soldarla.
</details>

## Resumen

- Sin esquema, se reconstruye solo el bloque de la avería. Antes de tocar: fotos de las dos caras (la de abajo en espejo para superponerla), luz por detrás en las placas de dos capas, la masa y los raíles de alimentación.
- La continuidad se mide sin alimentar y en ohmios: el pitido no distingue una pista de una resistencia pequeña o una bobina. La lista de uniones se convierte en redes con *union-find*.
- Resistencias SMD: tres cifras (dos de valor y los ceros: `100` son 10 Ω), cuatro cifras (tres y los ceros), la R como coma (`4R7`, `R100`) y EIA-96 (posición en la serie E96 más una letra: `29A` = 196 Ω, `10C` = 12,4 kΩ). Las letras R, S y H de EIA-96 cambian según el fabricante. Las 0402 y menores y los MLCC no llevan marca.
- Los códigos de los semiconductores no son únicos: el MMBT3904 es `1AM` en onsemi y `K1N` en Diodes, y `1A` son dos transistores distintos de dos fabricantes. Se busca por código y encapsulado, y se confirma midiendo y por el contexto.
- Con el esquema del bloque y la hoja de datos se predice lo que debe medirse: el regulador ajustable de la familia 1117 con 120 y 196 Ω da 3,30 V típicos (3,11 a 3,50 V en el peor caso) y mantiene 1,25 V entre VOUT y ADJ.
- Los bloques típicos se reconocen por su forma: el regulador por sus dos condensadores, el buck por su bobina y su divisor a FB (cuya tensión, funcionando, es la referencia del chip), el cargador por su resistencia de programación junto al conector de la batería, el driver por su puente y su resistencia de medida, y el microcontrolador por su desacoplo, su cristal y su reset.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Descifra estas marcas de resistencias SMD: 471, 4700, 2R2, 01B, 96X y 68C. ¿Cuál puede ser ambigua si la placa usa resistencias de un fabricante que no conoces: 47R, 01R o 330?</summary>

```python
E96 = [round(100 * 10 ** (k / 96)) for k in range(96)]
MULT = {"X": 0.1, "A": 1, "B": 10, "C": 100}
print(47 * 10 ** 1, 470 * 10 ** 0, float("2.2"))  # => 470 470 2.2
print(E96[0] * MULT["B"], round(E96[95] * MULT["X"], 1), E96[67] * MULT["C"])  # => 1000 97.6 49900
```

`471` = 470 Ω (tres cifras); `4700` = 470 Ω también (cuatro cifras: 470 y ningún cero), aunque con una tolerancia probable del 1 %; `2R2` = 2,2 Ω. En EIA-96: `01B` = 100 × 10 = 1 kΩ; `96X` = 976 × 0,1 = 97,6 Ω; `68C` = 499 × 100 = 49,9 kΩ.

La ambigua es `01R`: en EIA-96, la R es un multiplicador que no todos los fabricantes asignan igual (×0,1 según la nota de TT Electronics, junto con la X), y además podría confundirse con la R decimal. Con R como ×0,1 sería 10 Ω. `47R` es 47 Ω sin duda (la R como coma al final: 47,0 Ω) y `330` es 33 Ω en tres cifras. Ante la duda, la medida con el óhmetro fuera del circuito decide.
</details>

<details class="ej" markdown="1">
<summary>2. En el bloque del capítulo, alguien te da una lectura más: «R2.2 con U1.1: 0,2 Ω». ¿Qué cambia en las redes y qué significaría en la placa?</summary>

Esa lectura une la red de ADJ (R1.2, R2.1, U1.1) con la de masa. Con el mismo programa y la lectura añadida:

```python
lecturas = [
    ("J1.1", "C1.1", 0.2), ("C1.1", "U1.3", 0.3), ("J1.2", "C1.2", 0.1),
    ("C1.2", "R2.2", 0.2), ("U1.2", "C2.1", 0.2), ("U1.4", "U1.2", 0.1),
    ("C2.1", "R1.1", 0.3), ("R1.2", "U1.1", 0.2), ("U1.1", "R2.1", 0.2),
    ("C2.2", "J1.2", 0.2), ("R2.2", "U1.1", 0.2),
]
padre = {}

def raiz(p):
    padre.setdefault(p, p)
    while padre[p] != p:
        p = padre[p]
    return p

for a, b, ohmios in lecturas:
    if ohmios < 1.0:
        padre[raiz(a)] = raiz(b)
redes = {}
for p in padre:
    redes.setdefault(raiz(p), []).append(p)
print(len(redes))  # => 3
```

Quedan tres redes en lugar de cuatro: ADJ está unida a masa por menos de un ohmio, es decir, R2 está **puenteada**. Puede ser un puente de estaño entre sus pads o una R2 en cortocircuito. En la placa, con ADJ a masa, el regulador da `V_REF` en la salida: unos 1,25 V en lugar de 3,3 V. El microcontrolador no arrancaría o se quedaría en reset por su *brown-out* (capítulo 26 de *Electrónica digital*). La lupa sobre R2 lo confirma.
</details>

<details class="ej" markdown="1">
<summary>3. En un convertidor buck desconocido que da 5,0 V, mides 0,80 V en la patilla FB con el aparato funcionando. El divisor de la salida a FB tiene una resistencia marcada 5232 y otra marcada 01C. ¿Cuadra? ¿Qué tensión daría si alguien cambiara la de abajo por una marcada 103?</summary>

El lazo mantiene la referencia en FB, así que la salida es `V_FB·(1 + R_arriba/R_abajo)`. `5232` son 523 y dos ceros, 52,3 kΩ; `01C` es 100 × 100, 10,0 kΩ. La de arriba es la mayor (de la salida a FB) y la de abajo, la de FB a masa:

```python
v_fb = 0.80
print(round(v_fb * (1 + 52.3e3 / 10.0e3), 2))  # => 4.98
print(round(v_fb * (1 + 52.3e3 / 1e3), 1))  # => 42.6
```

4,98 V: cuadra con los 5,0 V medidos, y confirma que la referencia de esta familia es de 0,8 V. `103` son 10 kΩ también, el mismo valor (aunque probablemente del 5 % en vez del 1 %), así que la salida seguiría en unos 4,98 V, con algo más de dispersión entre unidades (capítulo 6). La pregunta tiene trampa: lo que importa es el valor, no el sistema de marcado. Si en cambio la pieza nueva fuera `102` (1 kΩ), la salida pediría 0,8 × 53,3 = 42,6 V, imposible: el convertidor se saturaría en su ciclo máximo y la salida subiría hasta casi la entrada, con riesgo para todo lo que alimenta.
</details>
