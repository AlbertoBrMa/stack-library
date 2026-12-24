# El campo eléctrico y el condensador

Hasta ahora, los circuitos del libro vivían en un presente eterno: conectabas la pila y cada tensión tomaba su valor al instante. Las resistencias no recuerdan nada. Pero la RAM de tu ordenador guarda bits como carga en condensadores diminutos, el flash de una cámara acumula energía durante segundos para soltarla en un milisegundo, y cada chip de una placa tiene al lado un condensador sin el que se reiniciaría a cada rato. Para todo eso hace falta un componente que **almacene**.

Ese componente es el **condensador**, que guarda carga separada, es decir, energía en un campo eléctrico. Vas a ver qué es ese campo (lo justo), de qué depende la **capacidad**, cuánta energía cabe y cómo se combinan varios condensadores; después, los reales, que se parecen poco al ideal. En la mesa cargarás uno con una pila y verás cómo el propio multímetro lo descarga. El tiempo, con sus exponenciales, llega en el capítulo 14.

## El campo eléctrico, lo justo

Las cargas del mismo signo se repelen y las de signo contrario se atraen (capítulo 2). ¿Cómo «sabe» un electrón que hay otra carga a un centímetro? La física responde con el **campo eléctrico**: cada carga modifica el espacio que la rodea, y otra carga situada allí nota una fuerza. Se dibuja con **líneas** que salen de las cargas positivas y entran en las negativas; donde están más juntas, la fuerza es mayor.

La tensión encaja aquí como **diferencia de potencial**: el trabajo que hace el campo al llevar un culombio de un punto a otro. Entre dos placas paralelas con tensión V y separación d, el campo es casi uniforme:

```text
E = V / d        (voltios por metro, V/m)
```

Misma tensión con placas más juntas, campo más intenso. Y todo aislante tiene un campo máximo antes de romperse con una chispa: para el aire seco, la cifra de referencia de los libros de física es de unos 3 MV/m (3 kV por milímetro), muy dependiente de la humedad y de la forma de los electrodos.

```python
E = 9.0 / 1e-3          # 9 V entre placas a 1 mm
print(f"{E:.0f} V/m")  # => 9000 V/m
print(round(3e6 / E))  # => 333
```

Una pila de 9 V queda 333 veces por debajo de la chispa. Por eso con pilas solo ves chispas al abrir un contacto, y esa tiene otra causa (capítulo 15).

!!! nota "Dónde falla la analogía hidráulica"
    Para el condensador se usa una tubería cortada por una membrana elástica: el agua empuja la membrana sin atravesarla y la membrana estirada guarda energía. Sirve para la intuición de carga y descarga, pero en un condensador nada se estira: la energía está en el campo, que no necesita medio y existe incluso en el vacío.

## Qué es un condensador

Un condensador son **dos conductores separados por un aislante**, que aquí se llama **dieléctrico**. El caso de libro son dos placas paralelas:

![Arriba, un condensador de placas paralelas: la placa A, cargada con signos +, y debajo la placa B, cargada con signos −; entre ellas, líneas de campo en forma de flechas verticales que van de la placa A a la B. Abajo, los símbolos: el condensador, dos rayas paralelas cortas entre dos cables; y el electrolítico, una raya recta marcada con + y otra curva.](figures/13-parallel-plates.svg "Las placas cargadas, el campo entre ellas y los símbolos del condensador y del electrolítico")

Conecta una pila: empuja electrones fuera de la placa A y los mete en la B, que quedan con +q y −q, **la misma cantidad**. Ningún electrón cruza el dieléctrico, pero mientras dura el movimiento circula corriente por los cables, y desde fuera parece que «pasa» por el condensador. Cuando su tensión iguala a la de la pila, la corriente se para.

Primera consecuencia práctica: **en continua y en régimen estable, un condensador es un circuito abierto**; solo deja pasar corriente mientras su tensión cambia. Si desconectas la pila, la carga se queda (salvo fugas): el condensador «recuerda» la tensión. Una celda de DRAM es eso, un condensador de femtofaradios que hay que refrescar cada pocos milisegundos (*Cómo funciona un ordenador*, capítulo 11).

## La capacidad: C = εA/d

La **capacidad** C es cuánta carga cabe por voltio, en **faradios** (F): 1 F guarda 1 culombio por voltio. Para placas paralelas:

```text
C = ε · A / d        ε = ε0 · εr        ε0 = 8,854 · 10⁻¹² F/m
```

- **Área A**: más placa, más sitio para la carga.
- **Distancia d**: placas más cerca se atraen más y caben más cargas con la misma tensión; pero el campo V/d crece y baja la tensión máxima.
- **Permitividad relativa εr**: el dieléctrico se **polariza** (sus moléculas se orientan) y su campo se opone en parte al de las placas; con menos campo neto, caben más cargas. El aire tiene εr ≈ 1; algunas cerámicas, miles.

```python
EPS0 = 8.854e-12

def capacidad(area, d, er=1.0):
    return EPS0 * er * area / d

c = capacidad(0.10 * 0.10, 1e-3)   # placas de 10 x 10 cm a 1 mm, en aire
print(f"{c * 1e12:.1f} pF")  # => 88.5 pF
area_1F = 1.0 * 1e-3 / EPS0        # área para 1 F con la misma separación
print(f"{area_1F / 1e6:.0f} km2")  # => 113 km2
```

Dos placas del tamaño de una servilleta dan 88,5 pF; para 1 F con aire harían falta 113 km². Por eso los valores prácticos van de **picofaradios** (10⁻¹² F) a **milifaradios**, y los fabricantes juegan con las tres variables: láminas larguísimas enrolladas, dieléctricos de micras y cerámicas de εr enorme.

## q = C·V y lo que significa

La definición escrita como fórmula es la que más usarás:

```text
q = C · V
```

Como la corriente es carga por segundo, una **corriente constante** I durante un tiempo t mete q = I·t y la tensión sube en línea recta: V = I·t/C. La netlist sigue la notación del capítulo 5 (nombre, nodos y valor; `0` es masa). Lo nuevo: la `C` con `IC=0` (tensión inicial), el análisis `tran`, que simula en el tiempo (`tran 1u 1m uic`: hasta 1 ms con pasos de como mucho 1 µs, partiendo de las condiciones iniciales), y `meas … find v(1) at=1m`, que lee una tensión en un instante:

```spice
Carga con corriente constante: V = I*t/C
I1 0 1 DC 1m
C1 1 0 10u IC=0
.control
tran 1u 1m uic
meas tran v1ms find v(1) at=1m
print v1ms  $ => 0,1 V
.endc
.end
```

1 mA durante 1 ms son 1 µC; en 10 µF, 0,1 V. Fíjate en que la tensión **no puede saltar**: cambiarla exige mover carga, y eso lleva tiempo. Es la idea central del capítulo 14.

## La energía almacenada: ½CV²

Cada culombio que entra hay que empujarlo contra la tensión que ya hay: al principio cuesta poco, al final V julios por culombio. La tensión frente a la carga es una recta de 0 a V, y el trabajo es el **área del triángulo**:

```text
W = ½ · q · V = ½ · C · V²
```

El doble de tensión guarda cuatro veces más energía. Dos ejemplos: un condensador de flash (supón 100 µF a 300 V) y un supercondensador de 10 F en una celda de 2,7 V, tensión habitual de estas celdas:

```python
def energia(c, v):
    return 0.5 * c * v**2

print(round(energia(100e-6, 300), 2), "J")  # => 4.5 J
print(round(energia(10, 2.7), 2), "J")  # => 36.45 J
print(round(energia(10, 2.7) / 3600, 4), "Wh")  # => 0.0101 Wh
```

0,01 Wh es del orden de mil veces menos que la batería de un móvil (capítulo 4). Un condensador no compite en **energía**, sino en **potencia**: el flash suelta sus 4,5 J en una fracción de milisegundo, miles de vatios durante un instante.

!!! nota "Seguridad: condensadores cargados"
    Un condensador guarda la carga **desconectado**. Los de alta tensión (flash de una cámara desechable, fuentes de red, microondas) pueden dar una descarga peligrosa días después de desenchufar: no los abras. En baja tensión, el riesgo es cortocircuitar un electrolítico grande o un supercondensador: corriente enorme durante un instante, chispa y metal fundido. Descárgalos con una resistencia (100 Ω a 1 kΩ) y comprueba 0 V antes de tocarlos con herramientas.

## Condensadores en paralelo y en serie

En **paralelo**, las placas quedan unidas de dos en dos: más área, y las capacidades **se suman**. En **serie**, la carga que sale de una placa entra en la siguiente: todos guardan la misma q y las tensiones se suman, como un dieléctrico más grueso:

```text
paralelo:  C = C1 + C2 + …
serie:     1/C = 1/C1 + 1/C2 + …
```

Justo al revés que las resistencias (capítulo 8). En serie, como V = q/C con la misma q, **el condensador pequeño se lleva la tensión grande**:

```python
def serie(*cs):
    return 1 / sum(1 / c for c in cs)

print(round(serie(10e-6, 22e-6) * 1e6, 3), "uF")  # => 6.875 uF
q = serie(10e-6, 22e-6) * 9.0           # la misma carga en los dos, con 9 V
print(round(q / 10e-6, 3), round(q / 22e-6, 3))  # => 6.187 2.812
```

La simulación lo confirma cargando la pareja con 1 mA durante 1 ms:

```spice
Dos condensadores en serie cargados con corriente constante
I1 0 1 DC 1m
C1 1 2 10u IC=0
C2 2 0 22u IC=0
.control
tran 1u 1m uic
meas tran vtot find v(1) at=1m
meas tran vc2 find v(2) at=1m
let ceq = 1m * 1m / vtot
print ceq  $ => 6,875 uF
print vtot - vc2  $ => 100 mV
print vc2  $ => 45,45 mV
.endc
.end
```

Poner electrolíticos en serie para aguantar más tensión tiene trampa: en continua, la tensión acaba repartida según sus **fugas**, que no son iguales. Las fuentes que lo hacen añaden resistencias de equilibrado en paralelo con cada uno.

## Condensadores reales

Un condensador real lleva acompañantes: una **resistencia en serie equivalente** (ESR), una pequeña **inductancia en serie** (ESL, que el capítulo 15 explica) y una **resistencia de fuga** en paralelo.

| Tipo | Valores típicos | Ventajas | Cuidado con |
|---|---|---|---|
| Cerámico de clase 1 (C0G/NP0) | pF a nF | estable | capacidad pequeña |
| Cerámico de clase 2 (X7R, X5R, Y5V) | nF a decenas de µF | pequeño, ESR muy baja | pierde capacidad con tensión y temperatura |
| Electrolítico de aluminio | µF a mF | mucha capacidad | polaridad, tensión, ESR, envejece |
| Película | nF a µF | estable, fugas mínimas | grande |
| Supercondensador | F a miles de F | capacidad enorme | 2,7 V o menos por celda |

Los **cerámicos multicapa** (MLCC) apilan decenas de capas de cerámica y metal en un cubito de un milímetro. Los de **clase 2** pierden capacidad **con la tensión continua aplicada** (*DC bias*). Murata lo ilustra en su guía técnica con un 100 µF de 6,3 V: con solo 1,8 V, el X5R pierde en torno a un 10 % y el Y5V en torno a un 40 %; los C0G apenas lo notan. Cuanto más pequeño el encapsulado y mayor la capacidad marcada, peor: mira la curva del fabricante para la referencia concreta.

Los **electrolíticos de aluminio** usan como dieléctrico una capa finísima de óxido formada sobre una lámina rugosa, con un electrolito como segunda placa. Ese óxido solo se mantiene con la tensión en el sentido correcto:

- **Polaridad**: la franja del cuerpo marca el **negativo**, y su pata suele ser más corta. Al revés, el óxido se degrada, la fuga crece, el electrolito se calienta y genera gas; las muescas de la tapa están para que reviente por ahí.
- **Tensión nominal**: nunca la superes. Para 9 V, uno de 16 V o 25 V.
- **Tolerancia**: ±20 % es lo normal (la letra **M** de muchas referencias). La serie FKS de Panasonic, por ejemplo, especifica ±20 % a 120 Hz y 20 °C.
- **Fuga**: la hoja de datos da un máximo. En la FKS, I ≤ 0,01·C·V µA (C en µF, V la nominal) dos minutos después de aplicar la tensión; otras permiten más (la KS-A de Panasonic: 0,05·C·V o 10 µA, lo mayor). La real suele quedar muy por debajo, pero varía mucho.
- **Vida**: el electrolito se seca con el calor. La FKS especifica 5000 h a 105 °C, con la capacidad dentro del ±30 % al final. Por eso son el primer sospechoso en una fuente vieja que falla.

## Leer el marcado

Los condensadores pequeños usan un código de tres cifras en **picofaradios**: dos cifras significativas y el número de ceros, más una letra de tolerancia de la norma IEC 60062 (la del código de colores, capítulo 3: J = ±5 %, K = ±10 %, M = ±20 %, Z = +80/−20 %).

```python
TOLERANCIA = {"J": "±5 %", "K": "±10 %", "M": "±20 %", "Z": "+80/-20 %"}

def leer_codigo(codigo):
    pf = int(codigo[:2]) * 10 ** int(codigo[2])
    return pf, TOLERANCIA.get(codigo[3:], "")

print(leer_codigo("104K"))  # => (100000, '±10 %')
print(leer_codigo("472"))  # => (4700, '')
print(leer_codigo("220J"))  # => (22, '±5 %')
```

`104` son 100 000 pF = 100 nF, el valor más habitual de la electrónica; `472`, 4,7 nF; `220`, 22 pF. Los electrolíticos llevan el valor escrito («100µF 25V») y los cerámicos de montaje superficial no llevan nada: hace falta un multímetro con escala de capacidad.

## El condensador de desacoplo

Junto a cada patilla de alimentación de cada chip de una placa (un Arduino, una Raspberry Pi, tu portátil) hay un condensador pequeño, casi siempre un cerámico de 100 nF: el **condensador de desacoplo**.

El porqué, sin matemáticas: un chip digital no consume una corriente constante. Cada vez que sus transistores conmutan (*Cómo funciona un ordenador*, capítulo 6) pide un tirón de corriente durante nanosegundos. La fuente está al final de pistas y cables que **se oponen a los cambios rápidos de corriente** (la inductancia, capítulo 15), y sin ayuda la tensión del chip caería en cada tirón; una caída suficiente cambia un bit o reinicia el procesador. El condensador, pegado a la patilla, es un **depósito local**: entrega la carga al momento y la fuente lo rellena con calma. Por eso tiene que estar **cerca**. El capítulo 14 le pone números, y el libro previsto *Diseño de placas* trata cómo colocarlo.

## En la mesa

Vas a cargar un condensador y verlo descargarse a través del multímetro, para comprobar que guarda la carga desconectado y que el voltímetro **no es invisible** (capítulo 5).

Material: un electrolítico de **10 µF** y al menos **16 V**, una pila de 9 V, el multímetro, un cronómetro y la placa de prototipos. La pata larga (la que no está junto a la franja) va al **positivo**.

1. Conecta el condensador a la pila unos segundos y desconecta la pila.
2. Mide en tensión continua sin quitar las puntas: anota V0 y arranca el cronómetro.
3. Anota la lectura cada 15 s durante dos minutos.
4. Vuelve a cargarlo, espera 60 s **sin el multímetro** y mide.

En muchos multímetros digitales, la resistencia de entrada en tensión continua es de 10 MΩ (míralo en tu manual: los hay de 11 MΩ o más), y el condensador se descarga a través de ella. El capítulo 14 deduce la fórmula; por ahora úsala: la caída depende de R·C = 10 MΩ · 10 µF = 100 s.

```python
import math

def v_descarga(v0, t, tau):
    return v0 * math.exp(-t / tau)

print([round(v_descarga(9.0, t, 100), 2) for t in (0, 30, 60, 120)])  # => [9.0, 6.67, 4.94, 2.71]
print(round(v_descarga(9.0, 60, 80), 2), round(v_descarga(9.0, 60, 120), 2))  # => 4.25 5.46
```

```spice
Electrolitico de 10 uF descargado por un voltimetro de 10 Mohm
C1 1 0 10u IC=9
Rmult 1 0 10meg
.control
tran 0.1 60 uic
meas tran v60 find v(1) at=60
print v60  $ => 4,94 V
.endc
.end
```

Con 9 V iniciales, deberías leer unos 4,9 V al minuto; la segunda línea del cálculo da el margen por la tolerancia del electrolítico (±20 %, de 8 µF a 12 µF): entre 4,25 V y 5,46 V. Con una pila nueva, que da algo más de 9 V, todo escala: lo que importa es el cociente V(60)/V0, entre 0,47 y 0,61. En el paso 4, la tensión debería caer muy poco: sin multímetro, solo queda la fuga del condensador. Esa diferencia demuestra que el que descargaba era tu instrumento. Despejando, puedes incluso **medir la resistencia de entrada de tu multímetro**: R = t / (C · ln(V0/V)), con el ±20 % del condensador.

## Avería

Repites el experimento con un electrolítico de 100 µF y 16 V del cajón. La tensión cae de 9 V a 4 V en un minuto, aunque con 10 MΩ debería tardar más de once minutos en llegar a la mitad. Conectado a la pila, está **tibio**, y su tapa está ligeramente **abombada**.

<details class="ej" markdown="1">
<summary>¿Qué le pasa y qué haces?</summary>

Las tres pistas apuntan a una **fuga enorme**. Calcula qué resistencia explica la caída, R = t / (C · ln(V0/V)), y cuánto pone el multímetro:

```python
t_mitad = 10e6 * 100e-6 * math.log(2)     # lo esperable: 10 Mohm y 100 uF
print(round(t_mitad / 60, 1), "min")  # => 11.6 min
r_total = 60 / (100e-6 * math.log(9 / 4))
r_fuga = 1 / (1 / r_total - 1 / 10e6)
print(round(r_total / 1e3), round(r_fuga / 1e3))  # => 740 799
```

Hay una vía interna de unos 800 kΩ: el dieléctrico ya no aísla. Y si se calienta con la pila, la corriente con tensión aplicada es mucho mayor que los 11 µA que deduces (que solo disiparían 0,1 mW): el óxido está dañado. La tapa abombada es gas del electrolito.

Comprueba la conexión: si la franja del negativo estaba en el positivo, lo montaste **al revés**, y eso lo explica todo. Desconéctalo, descárgalo con una resistencia y llévalo a un punto limpio: un electrolítico abombado o que ha estado al revés no se recupera.

En un aparato real, tapas abombadas o con restos marrones (típicas en fuentes de PC y placas base viejas) junto con reinicios o zumbidos son el diagnóstico más rápido de la electrónica. Se sustituyen por otros de la misma capacidad, igual o mayor tensión y temperatura máxima, y en fuentes, ESR igual o menor.
</details>

## Resumen

- El **campo eléctrico** es la forma en que una carga actúa a distancia; entre placas, E = V/d, y todo aislante tiene un campo máximo.
- Un **condensador** son dos conductores con un dieléctrico en medio. Ninguna carga lo cruza; en continua estable es un circuito abierto.
- **C = εA/d**; el faradio es enorme y los valores prácticos van de pF a mF.
- **q = C·V**: con corriente constante, la tensión sube en línea recta, y nunca salta.
- La energía es **½CV²**: poca frente a una batería, pero se suelta muy deprisa.
- En **paralelo** se suman las capacidades; en **serie**, los inversos.
- Los **cerámicos** de clase 2 pierden capacidad con la tensión; los **electrolíticos** tienen polaridad, tensión máxima, ±20 %, fuga y vida limitada.
- **104 = 100 nF**. El **desacoplo** de 100 nF junto a cada chip es un depósito local.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si duplicas la separación entre las placas de un condensador aislado y cargado, ¿qué pasa con la capacidad, la tensión y la energía?</summary>

C = εA/d **se reduce a la mitad**. La carga no tiene adónde ir, así que V = q/C **se duplica**, y la energía, W = q²/(2C), también **se duplica**. La energía extra sale de tu trabajo: las placas se atraen y separarlas cuesta. Queda guardada en el campo, que ocupa el doble de volumen con la misma intensidad.
</details>

<details class="ej" markdown="1">
<summary>2. Necesitas unos 50 µF y solo tienes electrolíticos de 22 µF y 100 µF, de 25 V. ¿Cómo los combinas y qué capacidad real esperas?</summary>

Dos de **100 µF en serie** dan 50 µF; dos de **22 µF en paralelo**, 44 µF, sin problemas de reparto de tensión. Con ±20 % en cada uno, cualquiera de las dos queda entre unos 40 µF y 60 µF:

```python
print(round(serie(100, 100), 1), 22 + 22)  # => 50.0 44
print(round(50 * 0.8), round(50 * 1.2))  # => 40 60
```

La diferencia entre 44 y 50 es menor que la incertidumbre. Si el circuito necesita 50 µF exactos, un electrolítico no es el componente adecuado.
</details>

<details class="ej" markdown="1">
<summary>3. Una placa con un microcontrolador a 3,3 V lleva como depósito un cerámico de 10 µF y 6,3 V, diminuto. En el prototipo había otro de 10 µF y 25 V, más grande, y funcionaba; con el nuevo, el micro se reinicia a veces al activar la radio. ¿Causa probable?</summary>

El *DC bias*. «10 µF» es la capacidad **sin tensión**. Con 3,3 V, más de la mitad de su nominal, el condensador pequeño de 6,3 V conserva bastante menos capacidad que el de 25 V, para el que 3,3 V es poco (recuerda el ejemplo de Murata: un 10 % menos en un X5R con solo 1,8 V sobre 6,3 V, y peor cuanto más tensión y menor encapsulado). Con menos capacidad, el tirón de la radio hace caer más la tensión y el micro detecta una caída de alimentación.

Se confirma con la curva de capacidad frente a tensión de las dos referencias y se soluciona eligiendo un condensador cuya capacidad **a 3,3 V** baste. Una lista de materiales con «10 µF» no basta, y una sugerencia de «cámbialo por uno más pequeño, que es igual» puede estar equivocada.
</details>
