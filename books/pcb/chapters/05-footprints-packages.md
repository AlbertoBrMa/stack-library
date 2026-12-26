# Huellas y encapsulados

El símbolo dice qué hace un componente; la **huella** dice dónde toca la placa. Es el dibujo, en cobre, máscara, pasta y serigrafía, de los sitios donde se van a soldar sus patillas, y es la única parte del diseño que tiene que coincidir **físicamente**, a décimas de milímetro, con un objeto que fabrica otra empresa. Si la huella es un poco grande, la pieza se suelda torcida o se levanta; si es un poco pequeña, la soldadura no moja la patilla; si sus pads están numerados al revés que el símbolo, el circuito queda perfectamente conectado a las patillas equivocadas, y ni el ERC ni el DRC lo ven.

Este capítulo explica qué lleva una huella por dentro (pads, máscara, pasta, courtyard, serigrafía), cómo se lee el dibujo de un encapsulado en una hoja de datos y cómo se pasa de sus cotas a los pads con la idea de IPC-7351: las uniones de puntera, talón y lado. El ejercicio central compara, número a número, el SOT-223 de la hoja del LM2940 con la huella oficial de KiCad 10. Después vienen los agujeros de las piezas con patillas y los errores que convierten una huella en una placa a la basura. La lectura de hojas de datos es el tema del capítulo 2, y el capítulo 4 acabó justo donde empieza este: el número de patilla es un contrato entre símbolo y huella.

## Qué hay dentro de una huella

Una huella de KiCad es un fichero `.kicad_mod` (en las bibliotecas, dentro de carpetas `.pretty`) con el mismo formato de S-expressions que el resto de ficheros (capítulo 3). Este es el principio de la huella del SOT-223 de tres patillas con la lengüeta unida a la 2, tal como viene en las bibliotecas de KiCad 10.0.9, y su pad 1:

```text
(footprint "SOT-223-3_TabPin2"
	(version 20260206)
	(generator "pcbnew")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "module CMS SOT223 4 pins")
	...
	(pad "1" smd roundrect
		(at -3.15 -2.3)
		(size 2 1.5)
		(layers "F.Cu" "F.Mask" "F.Paste")
		(roundrect_rratio 0.25)
```

El pad 1 es de montaje superficial (`smd`), un rectángulo con las esquinas redondeadas (el radio es el 25 % del lado corto), centrado a 3,15 mm a la izquierda y 2,3 mm por encima del origen, de 2 mm por 1,5 mm, y existe en tres capas: el cobre de la cara superior, la máscara y la pasta. El nombre `"1"` es lo que se empareja con la patilla 1 del símbolo. La lengüeta es otro pad, también llamado `"2"`: dos pads con el mismo número quedan en la misma red, que es lo que dice el `TabPin2` del nombre.

![Vista en planta, a escala, de la huella SOT-223-3_TabPin2 de KiCad 10. A la izquierda, tres pads de cobre de 1,5 por 2 mm numerados 1, 2 y 3 de arriba abajo; a la derecha, un pad grande de 3,8 por 2 mm, también numerado 2, para la lengüeta. Los pads llevan cobre, abertura de máscara y pasta. Entre ellos, el contorno del cuerpo en la capa de fabricación, de 3,7 por 6,7 mm, con un chaflán en la esquina del pin 1. La serigrafía son dos trazos en forma de L arriba y abajo del cuerpo, que no tocan los pads, y un triángulo relleno junto al pad 1. Todo está dentro de un rectángulo de trazos de 8,8 por 7,2 mm, el courtyard. El origen de la huella es el centro del cuerpo.](figures/05-footprint-layers.svg "Las capas de una huella: pads (cobre, máscara y pasta), cuerpo en la capa de fabricación, serigrafía y courtyard")

Cada capa tiene un destinatario distinto:

- **Cobre** (`F.Cu`, `B.Cu`): los pads. Es lo que va al Gerber de cobre y lo que el DRC mide para las separaciones.
- **Máscara** (`F.Mask`): las **aberturas** en la laca que cubre la placa. Donde hay abertura queda cobre al aire para soldar; donde no, la máscara protege y evita que la soldadura corra por las pistas.
- **Pasta** (`F.Paste`): las aberturas de la **plantilla** de acero (*stencil*) por la que se extiende la pasta de soldar antes de colocar las piezas (capítulo 23). Solo la llevan los pads SMD.
- **Serigrafía** (`F.SilkS`): la tinta con las marcas para montar y reparar: el contorno, la marca del pin 1, la referencia. No debe pisar los pads (se cortaría o mancharía la soldadura).
- **Fabricación** (`F.Fab`): el contorno real del cuerpo y el valor. No se fabrica; sirve para los planos de montaje y para ver la pieza en el editor.
- **Courtyard** (`F.CrtYd`): el espacio que reclama la pieza, cuerpo y pads más un margen. El DRC de KiCad avisa si dos courtyards se solapan, que es cómo se evita colocar dos piezas encima una de otra o tan cerca que no entre la boquilla de la máquina ni la punta del soldador. En esta huella, el courtyard queda 0,25 mm más allá del cuerpo y de los pads, como se lee en el propio fichero.

## La máscara y la pasta

La abertura de la máscara no tiene por qué ser igual que el pad. Hay dos formas de hacer un pad:

![Dos cortes de un pad sobre FR-4. A la izquierda, definido por el cobre o NSMD: la abertura de la máscara es más ancha que el pad de cobre, la máscara se queda apartada a los dos lados y la soldadura cubre el pad entero, incluidos sus bordes; el tamaño del pad lo define el grabado del cobre. A la derecha, definido por la máscara o SMD: el cobre es más ancho que la abertura, la máscara pisa sus bordes y la soldadura solo moja la parte que queda al aire; el tamaño del pad lo define la máscara.](figures/05-mask-defined.svg "Pad definido por el cobre (NSMD) y pad definido por la máscara (SMD)")

- **Definido por el cobre** (*non solder mask defined*, NSMD): la abertura es algo mayor que el pad, y la soldadura moja también los bordes del cobre. Es lo normal en casi todos los pads, porque el grabado del cobre es más preciso que el registro de la máscara.
- **Definido por la máscara** (*solder mask defined*, SMD, que no hay que confundir con montaje superficial): el cobre es mayor y la máscara pisa sus bordes. Se usa en pads muy pequeños de BGA o cuando interesa que el pad agarre mejor a la placa.

La hoja del LM2940 dibuja las dos variantes en sus «solder mask details»: para la NSMD, una abertura de 0,07 mm como máximo alrededor del cobre; para la SMD, una máscara que pisa al menos 0,07 mm el borde. Y su nota 5 dice que «las tolerancias de la máscara entre los pads y alrededor de ellos pueden variar según el fabricante». La expansión de la máscara se puede poner pad a pad, en la huella o en toda la placa; la huella de KiCad no lleva ninguna, y las placas de este libro la dejan en 0 (`pad_to_mask_clearance 0` en el `.kicad_pcb`), de modo que la abertura coincide con el pad y el ajuste fino queda para el fabricante, que conoce su proceso. Si tu fabricante pide otra cosa, sus reglas mandan (capítulo 21).

La pasta sigue otra lógica: la cantidad de soldadura. Una abertura de plantilla igual que el pad funciona en pads pequeños; en uno grande, como la lengüeta del SOT-223, tanta pasta hace flotar la pieza o deja burbujas. Por eso el «stencil design» de TI, para una plantilla de 0,125 mm, reparte la pasta de la lengüeta en cuatro ventanas de 1,41 por 0,96 mm en lugar de una sola.

## Leer el dibujo del encapsulado

Toda hoja de datos seria termina con el **dibujo mecánico** de cada encapsulado: vistas acotadas con mínimos y máximos, y a menudo un ejemplo de huella (*land pattern*) y de plantilla. El SOT-223 del LM2940 se llama en la hoja de TI **DCY0004A**, y sus notas dicen que las cotas están en milímetros, que las que van entre paréntesis son solo de referencia y que sigue el registro JEDEC TO-261. Las cotas que hacen falta para la huella, leídas del dibujo:

| Cota | Mínimo | Máximo |
|---|---|---|
| De punta a punta de las patillas | 6,7 mm | 7,3 mm |
| Cuerpo, ancho (sin patillas) | 3,3 mm | 3,7 mm |
| Cuerpo, largo | 6,3 mm | 6,7 mm |
| Ancho de las patillas 1, 2 y 3 | 0,66 mm | 0,84 mm |
| Ancho de la patilla 4 (lengüeta) | 2,9 mm | 3,1 mm |
| Largo del pie apoyado | 0,75 mm | (no lo da) |
| Paso entre patillas | 2,3 mm (exacto) | |

Tres cosas a fijarse en cualquier dibujo. Las cotas con **mínimo y máximo** son las que el fabricante garantiza, y con ellas se calcula el peor caso. Las cotas **exactas** (básicas), como el paso de 2,3 mm o los 4,6 mm entre las patillas 1 y 3, son posiciones teóricas: el error lo recogen otras cotas. Y las cotas **entre paréntesis** son de referencia: sirven para entender el dibujo, no para calcular. El ejemplo de huella de TI, por ejemplo, va todo entre paréntesis: pads de 2,15 por 0,95 mm para las patillas 1 a 3, uno de 2,15 por 3,25 para la lengüeta y 5,8 mm entre los centros de las dos filas. Su nota 4 avisa de que «IPC-7351 puede tener diseños alternativos».

## De las cotas a los pads: puntera, talón y lado

Un pad no es la sombra de la patilla. Para que la soldadura forme una buena unión, el pad tiene que sobresalir de la patilla en tres direcciones, y cada sobrante tiene nombre:

- **Puntera** (*toe*): lo que sobresale el pad por fuera de la punta de la patilla. Ahí se forma el menisco visible de soldadura, el que se inspecciona.
- **Talón** (*heel*): lo que sobresale por dentro, bajo la curva de la patilla. Es la unión que más aguanta mecánicamente.
- **Lado** (*side*): lo que sobresale a cada lado del ancho de la patilla.

La idea de IPC-7351 (la norma de huellas de IPC, hoy acompañada por la guía genérica IPC-7352, revisada en mayo de 2023) es fijar **un objetivo para cada sobrante** según el tipo de patilla y la densidad, y calcular el pad para que el objetivo se cumpla en el **peor caso** de las tolerancias de la pieza, de la fabricación de la placa y de la colocación, combinadas estadísticamente. La norma define tres **niveles de densidad**: A, con más cobre (para placas sin problemas de espacio o soldadura a mano), B, el nominal, y C, con el mínimo, para placas muy densas. Las tablas con los objetivos de cada nivel están en la norma, que es de pago, y no las reproduzco: las cifras que circulan por internet no coinciden entre sí. Lo que sí se puede hacer sin la norma es el cálculo inverso, que es el que importa para revisar una huella: **dada una huella, ¿cuánto sobra en cada dirección en el peor caso?**

En una fila de patillas de ala de gaviota, con todo medido desde el centro del encapsulado:

- La **puntera** peor es la del pad contra la punta más lejana posible, la de la cota máxima de punta a punta: `borde exterior del pad − E_máx/2`.
- El **talón** peor es el del pie con el borde interior más hacia fuera, que es el de las puntas más lejanas y el pie más corto: `(E_máx/2 − L_mín) − borde interior del pad`.
- El **lado** peor es el de la patilla más ancha: `(ancho del pad − b_máx)/2`.

Con las cotas de TI y las dos huellas, la de su ejemplo y la oficial de KiCad (los números de los pads, leídos de su fichero):

```python
# Cotas del SOT-223 (DCY0004A) de la hoja del LM2940, en mm: (mínimo, máximo)
E_PUNTAS = (6.7, 7.3)    # de punta a punta de las patillas
L_PIE = 0.75             # largo del pie apoyado, mínimo (la hoja no da máximo)
B_PATILLA = (0.66, 0.84) # ancho de las patillas 1 a 3
PASO = 2.3

def pads(centro_x, largo, ancho):
    """Bordes interior y exterior (distancia al centro) y ancho de una fila de pads."""
    return centro_x - largo / 2, centro_x + largo / 2, ancho

huellas = {
    "TI": pads(5.8 / 2, 2.15, 0.95),
    "KiCad": pads(3.15, 2.0, 1.5),
}

def uniones(interior, exterior, ancho):
    puntera = exterior - E_PUNTAS[1] / 2
    talon = (E_PUNTAS[1] / 2 - L_PIE) - interior
    lado = (ancho - B_PATILLA[1]) / 2
    return puntera, talon, lado

for nombre, (interior, exterior, ancho) in huellas.items():
    p, t, l = uniones(interior, exterior, ancho)
    print(f"{nombre}: puntera {p:.3f}, talón {t:.3f}, lado {l:.3f} mm; hueco {PASO - ancho:.2f} mm")
```

```text
TI: puntera 0.325, talón 1.075, lado 0.055 mm; hueco 1.35 mm
KiCad: puntera 0.500, talón 0.750, lado 0.330 mm; hueco 0.80 mm
```

![Comparación a escala de un pad del SOT-223 con la patilla en el peor caso. El eje horizontal va de 0 a 4,6 mm desde el centro del encapsulado, con una línea de trazos en 1,85 mm que marca el borde máximo del cuerpo. En las dos filas, el pie de la patilla ocupa de 2,9 a 3,65 mm. Arriba, el pad del ejemplo de TI va de 1,825 a 3,975 mm: talón de 1,075 mm y puntera de 0,325 mm. Abajo, el pad de la huella SOT-223-3_TabPin2 de KiCad va de 2,15 a 4,15 mm: talón de 0,750 mm y puntera de 0,500 mm.](figures/05-sot223-lands.svg "El mismo pie de patilla sobre el pad de TI y sobre el de KiCad: dos repartos distintos entre talón y puntera")

Las dos huellas son válidas y responden a criterios distintos. La de TI mete el pad bajo el cuerpo (empieza en 1,825 mm, dentro del borde del cuerpo, que llega a 1,85 como mucho) para dar mucho talón, y es estrecha: solo 0,055 mm de lado en el peor caso, pero 1,35 mm de hueco entre pads, que hace casi imposible un puente de soldadura. La de KiCad es más ancha y más larga hacia fuera: más puntera, donde se ve y se repasa con el soldador, más lado y un hueco de 0,8 mm, todavía cómodo. Para soldar a mano, la de KiCad es más agradecida; para una placa densa soldada en horno, la de TI ocupa menos. Lo que no sería válido es una huella con puntera o talón negativos: el pie se saldría del pad en el peor caso.

La lengüeta se comprueba igual con su ancho, de 2,9 a 3,1 mm:

```python
for nombre, ancho in (("TI", 3.25), ("KiCad", 3.8)):
    print(nombre, f"{(ancho - 3.1) / 2:.3f} mm de lado")
```

```text
TI 0.075 mm de lado
KiCad 0.350 mm de lado
```

Una huella de biblioteca, por oficial que sea, no es palabra de ley: es un compromiso para un uso medio. Si la pieza que compras es de otro fabricante, con otras cotas, se repite la cuenta con sus cotas.

## Las piezas con patillas

En una pieza de montaje por agujero (THT), lo que importa es el **taladro**. Si es justo, la patilla no entra (o entra a la fuerza y no deja sitio para que suba la soldadura); si es demasiado grande, la soldadura tiene que rellenar un hueco grande y la unión es peor. La convención de las bibliotecas de KiCad (la *KiCad Library Convention*, regla F7.6) dice que, en los pads soldados, el agujero mínimo es el **diámetro máximo de la patilla más 0,2 mm**, que atribuye a las recomendaciones de IPC-2222 para clase 2, y que los tamaños de agujero son los **acabados**, tras el metalizado, no los de la broca.

Las patillas de un TO-220 son rectangulares, así que lo que tiene que pasar por el agujero es su diagonal. Uno de los dibujos de TO-220 de la hoja del LM2940 (el NDG0003F) da para las patillas un ancho de 0,81 ± 0,12 mm y un grueso de 0,38 mm, +0,17/−0,02:

```python
import math

ancho_max = 0.81 + 0.12
grueso_max = 0.38 + 0.17
diagonal = math.hypot(ancho_max, grueso_max)
print(round(diagonal, 2), "mm de diagonal;", round(diagonal + 0.2, 2), "mm de agujero")  # => 1.08 mm de diagonal; 1.28 mm de agujero
```

La huella `TO-220-3_Vertical` de KiCad 10 trae un taladro de 1,1 mm (su descripción remite a un dibujo de Vishay, no al de TI). La patilla de TI más gorda entra con 0,02 mm de holgura, menos que la que pide la regla; con la nominal (unos 0,9 mm de diagonal) va sobrada. En la práctica, los TO-220 entran en agujeros de 1,1 mm sin problemas, pero la cuenta enseña dos cosas: que la huella genérica de un encapsulado no está hecha con los números de tu fabricante, y que la tolerancia del agujero acabado, que publica cada fabricante de placas, se come parte de esa holgura. Con margen de sobra no hay que preocuparse; con 0,02 mm, sí.

El otro número de un pad pasante es el **anillo** (*annular ring*): el cobre que queda alrededor del agujero. En la huella del TO-220, pads de 1,905 por 2 mm con taladro de 1,1:

```python
print(f"{(1.905 - 1.1) / 2:.2f} mm de anillo en el lado estrecho")  # => 0.40 mm de anillo en el lado estrecho
```

Las reglas de las placas de este libro piden un anillo mínimo de 0,15 mm; el fabricante tiene el suyo, porque la broca nunca cae exactamente en el centro del pad. Un anillo de 0,4 mm, además, deja sitio para el menisco de soldadura y para resoldar una vez sin levantar el pad. Los pads pasantes no llevan abertura de pasta: según la misma convención de KiCad (regla F7.4), la máscara se retira para poder soldar, pero no reciben pasta en la plantilla.

## Una huella mal hecha arruina la placa

Los errores de huella tienen algo en común: el ERC y el DRC no los ven, porque el diseño es coherente consigo mismo. Los clásicos:

**El patillaje cambiado.** El caso del LM1117 del capítulo 4 (patillas 1 GND, 2 OUT, 3 IN) frente al LM2940 (1 IN, 2 GND, 3 OUT), con la misma huella TO-220. O el de los transistores en TO-92: en las bibliotecas de KiCad, el 2N3904 usa el símbolo `Q_NPN_EBC` (emisor, base, colector) y el BC547 el `Q_NPN_CBE` (colector, base, emisor), los dos con la huella `TO-92_Inline`. La huella es la misma; lo que cambia es qué patilla del transistor cae en cada pad. Si alguien monta uno en lugar del otro, el transistor queda con colector y emisor cambiados. Es la avería de este capítulo.

**La vista de abajo.** Los dibujos de conectores y de algunos encapsulados se dan a veces visto desde abajo (*bottom view*), y quien copia la huella sin mirarlo la dibuja en espejo: la patilla 1 queda donde debería ir la última de la fila. En un conector de 2×3 como el de ISP, el espejo cambia MISO por GND. Todos los dibujos dicen desde dónde se miran: búscalo antes de copiar.

**El paso que casi coincide.** Hay conectores de 2,5 mm y de 2,54 mm (0,1 pulgadas), y en una huella de dos patillas nadie nota la diferencia. En una tira larga, el error se acumula:

```python
for n in (2, 10, 20, 40):
    print(f"{n:2d} patillas: {(n - 1) * (2.54 - 2.5):.2f} mm de error en la última")
```

```text
 2 patillas: 0.04 mm de error en la última
10 patillas: 0.36 mm de error en la última
20 patillas: 0.76 mm de error en la última
40 patillas: 1.56 mm de error en la última
```

Con 20 patillas, la última está desviada 0,76 mm: más de lo que absorbe la holgura de un agujero (la regla de antes deja 0,2 mm sobre la patilla) y el conector no entra.

**El encapsulado que se llama igual.** «SOT-23» no garantiza nada sobre qué patilla es cuál, solo sobre dónde están. Un MMBT3904 en SOT-23 usa en KiCad el símbolo `Q_NPN_BEC` (1 base, 2 emisor, 3 colector), y un MOSFET pequeño en el mismo encapsulado tiene sus propias asignaciones de puerta, fuente y drenador, que hay que leer en su hoja. Y hay variantes del mismo encapsulado con distinta anchura de cuerpo (SOIC estrecho y ancho) o distinto grueso, que caben en la misma familia de nombres y no en la misma huella.

**El pad térmico olvidado.** Muchos encapsulados modernos tienen debajo una almohadilla expuesta que hay que soldar a la placa (la hoja del LM2940 lo dice de su WSON: «se debe soldar a la placa por razones térmicas y mecánicas»). Una huella sin ese pad deja el chip sin su disipador (capítulo 19).

La defensa contra todos es la misma y es barata. Antes de fabricar, **imprime la placa a escala 1:1** (comprueba con una regla que la escala es exacta) y pon encima las piezas reales: las patillas tienen que caer en los pads y la marca del pin 1 en su sitio. Y comprueba cada huella contra la hoja de datos de la pieza que vas a comprar, no contra la de una pieza parecida. KiCad ayuda con su visor 3D, que monta los modelos de las piezas sobre la placa, pero el modelo 3D también puede estar mal emparejado: la hoja de papel con la pieza encima no miente.

## En la mesa

Esta práctica comprueba una huella contra la pieza real, sin fabricar nada. Necesitas un calibre (pie de rey) de 0,05 mm o mejor, la impresora, una regla y, si los tienes, un regulador en TO-220 (el LM2940 del capítulo 6 de *Electrónica de potencia* sirve), un transistor en TO-92 y una tira de pines de 2,54 mm.

**El agujero del TO-220.** Mide con el calibre el ancho y el grueso de una patilla del TO-220, justo por debajo del ensanchamiento donde se apoya, y calcula su diagonal y el agujero que pediría la regla de KiCad. Con las cotas nominales del dibujo NDG0003F, el valor esperado es:

```python
d = math.hypot(0.81, 0.38)
print(round(d, 2), "mm de diagonal;", round(d + 0.2, 2), "mm de agujero")  # => 0.89 mm de diagonal; 1.09 mm de agujero
```

Si tu regulador es de otro fabricante, sus patillas pueden ser algo distintas: con lo que midas, compara con el taladro de 1,1 mm de la huella de KiCad.

**La impresión 1:1.** Exporta o dibuja a escala 1:1 la huella SOT-223 de la figura (o cualquier huella de una placa tuya), imprímela sin ajustar a la página y mide con la regla una cota conocida: el paso de 2,3 mm entre pads de un SOT-223 o la distancia de 20,32 mm entre la primera y la novena patilla de una tira de 2,54 mm (`8 × 2,54`). Si la impresión ha escalado aunque sea un 2 %, esa cota sale 0,4 mm más larga, y lo notarás. Pon encima las piezas que tengas y mira si cada patilla cae en su pad.

**El patillaje del TO-92.** Con el multímetro en la prueba de diodos, identifica las patillas de tu transistor (la base es la que conduce hacia las otras dos; en un NPN, con la punta roja en la base). Compara con la hoja de datos de ese modelo exacto y con la huella `TO-92_Inline` de KiCad, cuyo pad 1 es el rectangular. Valor esperado: en un 2N3904, emisor, base y colector en los pads 1, 2 y 3; en un BC547, colector, base y emisor.

## Avería

Una placa con un ATmega328P enciende un LED rojo por PB5 a través de un transistor: la salida de 5 V del microcontrolador va por una resistencia de 1 kΩ a la base de un 2N3904, el emisor a masa y el LED, con una resistencia de 150 Ω, desde 5 V al colector. El esquema y la huella (`TO-92_Inline`, con el símbolo del 2N3904) están bien, pero en el montaje se acabaron los 2N3904 y se puso un BC547, «que es equivalente». El LED se enciende, pero muy débil. Mides con PB5 en alto: 0,74 V en la base y 2,45 V en el pad del colector, frente a los 0,1 V que esperabas en un transistor saturado. ¿Qué ha pasado?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El BC547 es un NPN de características parecidas, pero su patillaje en TO-92 es **colector, base, emisor**, el contrario del 2N3904. En la huella, el pad 1 (el del emisor del 2N3904, unido a masa) tiene ahora el colector del BC547, y el pad 3 (el de la red del LED) su emisor. El transistor trabaja en **activa inversa**: con el colector y el emisor intercambiados, su ganancia de corriente es muy pequeña, porque el transistor está construido de forma asimétrica (el emisor, mucho más dopado que el colector). La simulación de los dos montajes, con el modelo de los libros anteriores para el 2N3904 (que toma una ganancia inversa `BR = 1`) y el del LED rojo:

```spice
Interruptor con NPN: bien montado frente a colector y emisor cambiados
V5 vcc 0 5
Vio io 0 5
* Bien: colector en c1, emisor a masa
Rl1 vcc a1 150
D1 a1 c1 DLEDR
Rb1 io b1 1k
Q1 c1 b1 0 Q2N3904
* Mal: el pad del colector tiene el emisor y el de masa, el colector
Rl2 vcc a2 150
D2 a2 c2 DLEDR
Rb2 io b2 1k
Q2 0 b2 c2 Q2N3904
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.control
op
let iled1 = (v(vcc) - v(a1)) / 150
let iled2 = (v(vcc) - v(a2)) / 150
let vc1 = v(c1)
let vc2 = v(c2)
let vb2 = v(b2)
print iled1  $ => 18,8 mA
print iled2  $ => 4,23 mA
print vc1  $ => 78,7 mV
print vc2  $ => 2,45 V
print vb2  $ => 744 mV
.endc
.end
```

Bien montado, el transistor se satura con 0,08 V y el LED lleva unos 19 mA. Con el patillaje cambiado, la corriente del LED es la de la base multiplicada por la ganancia inversa: unos 4 mA, y el pad del «colector» se queda a 2,45 V, como mediste. Con un transistor real, la ganancia inversa no es exactamente 1, así que tus números pueden diferir algo de la simulación, pero el síntoma es el mismo: algo de corriente y nada de saturación.

El ERC y el DRC no pueden verlo: el diseño es correcto para un 2N3904. El error está en la sustitución. Arreglo: poner un 2N3904 o montar el BC547 girado 180° (sus patillas caen entonces en el orden correcto, con la cara plana al revés que la serigrafía). Y para la próxima vez, el campo de la referencia del fabricante en el esquema (capítulo 4) y una nota en la lista de materiales: «sustituir solo por un NPN con patillaje E-B-C».
</details>

## Resumen

- Una huella es un conjunto de pads con número, más capas que no son cobre: máscara (las aberturas para soldar), pasta (la plantilla), serigrafía (las marcas), fabricación (el cuerpo) y courtyard (el espacio que reclama la pieza, que el DRC comprueba).
- Los pads normales son definidos por el cobre (NSMD): la abertura de la máscara es algo mayor. La expansión la ajusta el fabricante a su proceso; en los pads grandes, la pasta se reparte en varias ventanas.
- El dibujo del encapsulado da cotas con mínimo y máximo (para el peor caso), cotas exactas (posiciones teóricas) y cotas de referencia entre paréntesis.
- Un pad tiene que sobresalir de la patilla en puntera, talón y lado en el peor caso de tolerancias. IPC-7351 fija los objetivos por niveles de densidad (A, B, C); el cálculo inverso permite revisar cualquier huella sin la norma.
- Dos huellas válidas del mismo encapsulado pueden repartir el cobre de forma distinta: la de TI da más talón y separación; la de KiCad, más puntera y lado.
- En THT, el agujero acabado mínimo es el diámetro máximo de la patilla más 0,2 mm (convención de KiCad, de IPC-2222); en patillas rectangulares cuenta la diagonal.
- Patillajes distintos con la misma huella, dibujos vistos desde abajo y pasos de 2,5 frente a 2,54 mm son errores que ni el ERC ni el DRC detectan: se encuentran imprimiendo a 1:1 y comparando con la hoja de la pieza que se compra.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el talón se calcula con la cota máxima de punta a punta y el pie más corto, y no con las cotas nominales?</summary>

Porque se busca el peor caso del talón, que es cuando el borde interior del pie queda lo más lejos posible del borde interior del pad. Ese borde está en `E/2 − L` desde el centro: crece con `E` (las puntas más hacia fuera) y con un `L` pequeño (un pie corto). Con `E` máximo y `L` mínimo, el borde interior del pie está en `3,65 − 0,75 = 2,9 mm`; con valores nominales estaría más hacia dentro y el talón parecería mayor de lo que una pieza real del lote puede tener. La puntera tiene su propio peor caso, con la punta más hacia fuera (`E` máximo), que en este encapsulado coincide. Calcular con nominales da huellas que funcionan con la pieza media y fallan con una parte del lote, que es el peor tipo de fallo: intermitente y difícil de reproducir.
</details>

<details class="ej" markdown="1">
<summary>2. Un conector tiene patillas cuadradas de 0,64 mm de lado (tolerancia ±0,05 mm). Calcula el agujero acabado con la regla de KiCad y compáralo con un taladro de 1,0 mm.</summary>

La patilla más gruesa es de 0,69 mm de lado, y lo que pasa por el agujero es su diagonal:

```python
lado = 0.64 + 0.05
d = math.hypot(lado, lado)
print(round(d, 3), "mm;", round(d + 0.2, 2), "mm de agujero")  # => 0.976 mm; 1.18 mm de agujero
```

La diagonal máxima es de casi 0,98 mm, y la regla pide un agujero acabado de 1,18 mm. Con 1,0 mm, la patilla más gruesa entraría con 0,02 mm de holgura, menos que la tolerancia del agujero de cualquier fabricante: unas patillas entrarán y otras no. Hay que subir el taladro a 1,2 mm (el valor redondo más cercano por encima) y comprobar que el anillo sigue cumpliendo con el pad que se elija.
</details>

<details class="ej" markdown="1">
<summary>3. Vas a sustituir en una placa ya fabricada un LM2940 en SOT-223 por otro LDO en SOT-223 de otro fabricante, que según su hoja tiene la misma función y la misma tensión de salida. ¿Qué compruebas antes de soldarlo?</summary>

Cuatro cosas, en este orden. **El patillaje**: que la patilla 1 sea la entrada, la 2 y la lengüeta la masa y la 3 la salida, como en el LM2940. Muchos LDO en SOT-223 tienen la lengüeta unida a la salida (como el LM1117, que en KiCad usa precisamente huellas `TabPin2` con la 2 como salida), y en esa placa la lengüeta está soldada a la masa: el regulador quedaría con su salida en cortocircuito. **Las cotas**: que el ancho de las patillas, el de la lengüeta y la distancia de punta a punta permitan sobrantes positivos con los pads que ya tiene la placa (con la cuenta de este capítulo). **El condensador de salida**: el LM2940 necesita un electrolítico con ESR entre 0,1 y 1 Ω; otro LDO puede exigir un cerámico, y el electrolítico de la placa lo haría oscilar (capítulo 5 de *Electrónica de potencia*). **Lo térmico**: que su resistencia térmica en SOT-223, con el cobre de la placa, aguante la potencia que va a disipar. Un regulador «equivalente» es equivalente solo después de esas cuatro comprobaciones.
</details>
