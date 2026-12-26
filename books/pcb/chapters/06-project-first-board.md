# Proyecto de mesa: primera placa

Vas a convertir en una placa de circuito impreso la fuente regulada de 5 V y 1 A del capítulo 6 de *Electrónica de potencia*: el LM2940 en TO-220 con su condensador de entrada, su electrolítico de salida y un disipador. Allí la montaste con cables y una regleta; aquí harás el recorrido completo de cualquier placa: el esquema, la colocación de las piezas, el rutado, las comprobaciones de KiCad, los ficheros para el fabricante y, si la fabricas, el montaje y las medidas. Es una placa sencilla a propósito, toda de agujero pasante y de dos capas, para que cada decisión se vea y se pueda razonar.

Repasa la hoja de datos del LM2940 (capítulo 2), los ficheros de KiCad y lo que comprueban el ERC y el DRC (capítulo 3), el esquema de esta misma fuente (capítulo 4) y las huellas del TO-220 y de las piezas de patillas (capítulo 5). La parte térmica es la del capítulo 6 de *Electrónica de potencia*; aquí no se repite, se usa.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: cada decisión de la placa tiene un porqué que está en los capítulos anteriores, y el objetivo es que lo encuentres tú. Las pistas están plegadas; ábrelas solo cuando te atasques. Fabricar la placa es opcional: el diseño se puede hacer entero en KiCad, y las etapas de montaje y medida valen también para un montaje en placa perforada que siga la misma colocación. Seguridad: la fuente se alimenta con una fuente de laboratorio de 9 V (nada se conecta a la red de 230 V), pero con 1 A el regulador disipa más de 4 W: el disipador llega a unos 70 °C y las resistencias de carga pasan de 60 °C. No los toques en marcha ni al apagar, mide las temperaturas con el termopar, limita la corriente de la fuente a 1,3 A y suelda con la placa sin alimentar, en un sitio ventilado.

## Qué vas a construir

El esquema es el del capítulo 4, ya ordenado: la entrada a la izquierda, la salida a la derecha y la masa abajo.

![Esquema eléctrico de la fuente regulada, dibujado con la entrada a la izquierda y la masa abajo. El conector J1, de 9 V (admite de 6 a 26 V), entra por la izquierda a la red VIN, donde está el punto de prueba TP1. VIN llega a C1, de 0,47 µF, 50 V y dieléctrico X7R, que va a masa, y a la patilla 1 (IN) de U1, un LM2940CT-5.0. La patilla 2 (GND) de U1 baja a la línea de masa, que recorre todo el esquema por abajo. La patilla 3 (OUT) va a la red +5V, con el electrolítico C2 de 47 µF y 35 V, con una nota de ESR entre 0,1 y 1 Ω, a masa; la resistencia R1 de 1 kΩ y ¼ W en serie con el LED verde D1 a masa; el punto de prueba TP2 y el conector de salida J2, de 5 V y 1 A. La línea de masa une J1 GND, el punto de prueba TP3, C1, U1, C2, D1 y J2 GND, y lleva el símbolo de masa bajo U1.](figures/04-supply-schematic.svg "El esquema de la fuente, el mismo del capítulo 4")

Y esta es la placa terminada: 60 por 40 mm, con una borna de tornillo para la entrada en el borde izquierdo, otra para la salida en el derecho, el regulador de pie en el borde de arriba con la lengüeta hacia fuera, los dos condensadores pegados a él, un piloto, tres puntos de prueba y cuatro taladros de M3 en las esquinas.

![Vista de la placa regulated-supply desde la cara superior, de 60 por 40 mm. Arriba, en el centro, el regulador U1 en TO-220 vertical, con sus tres pads en fila (el 1, cuadrado, a la izquierda) y la lengüeta hacia el borde; por encima del borde, una silueta discontinua marca el disipador, que queda fuera de la placa. Debajo del pad 1 de U1 está el condensador C1, vertical, con su pad de VIN arriba y el de masa abajo; a la derecha de U1, el electrolítico C2, con su pad positivo a la izquierda. A la izquierda, la borna J1, con la entrada del cable hacia el borde, el pad de masa (−) arriba y el de VIN (+) abajo, y el texto IN 6-26 V; a la derecha, la borna J2, con el pad de masa (−) arriba y el de +5 V (+) abajo, y el texto OUT 5 V 1 A. Los puntos de prueba TP1 (VIN), TP2 (+5 V) y TP3 (masa), la resistencia R1 y el LED D1 abajo a la derecha, y los cuatro taladros en las esquinas. Unas flechas azules gruesas siguen la ida de la corriente por las pistas de 1,5 mm de la cara superior: del + de J1, por TP1, sube a C1 y llega al pad 1 de U1; del pad 3 de U1 baja por C2 y va por TP2 hasta el + de J2. Unas flechas discontinuas marcan la vuelta por los planos de masa: del − de J2 a la patilla 2 de U1, y de ahí al − de J1. El resto de la cara superior es un plano de masa.](figures/06-supply-board.svg "La placa terminada: la corriente va por las pistas de arriba y vuelve por los planos de masa")

El diseño completo está en `books/pcb/designs/regulated-supply/`: el `build.py` que lo genera y los ficheros de KiCad que puedes abrir directamente (`regulated-supply.kicad_pro`). Las etapas de este capítulo cuentan cómo se llegó a él y por qué es así. Para regenerarlo y comprobarlo, como en el capítulo 3:

```text
$ python3.14 tools/check_designs_kicad.py books/pcb/designs/regulated-supply
== regulated-supply: OK
```

El `python3.14` tiene que ser uno que tenga el módulo `pcbnew` de KiCad; en Linux suele ser el del sistema (`/usr/bin/python3.14` en la máquina del autor), no el de un entorno virtual.

## Lo que necesitas

**Para diseñar:** KiCad 10 (con `kicad-cli`, que viene incluido) y, si quieres regenerar el diseño desde su fuente, el repositorio del libro con un Python que tenga `pcbnew`.

**Para fabricar y montar** (opcional), la lista de materiales sale del esquema, con la huella de KiCad de cada pieza:

| Ref. | Pieza | Huella de KiCad |
|---|---|---|
| J1, J2 | Borna de tornillo de 2 polos, paso de 5,08 mm | `TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal` |
| C1 | 0,47 µF, 50 V, cerámico X7R de patillas, paso de 5 mm | `Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm` |
| U1 | LM2940CT-5.0 o LM2940T-5.0, TO-220 | `Package_TO_SOT_THT:TO-220-3_Vertical` |
| C2 | 47 µF, 35 V, electrolítico radial de 6,3 mm de diámetro y paso de 2,5 mm, con ESR entre 0,1 y 1 Ω | `Capacitor_THT:CP_Radial_D6.3mm_P2.50mm` |
| R1 | 1 kΩ, ¼ W, 5 %, axial | `Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal` |
| D1 | LED verde de 3 mm | `LED_THT:LED_D3.0mm` |
| TP1–TP3 | Bucle de prueba para taladro de 1 mm | `TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm` |
| H1–H4 | Taladro de M3 sin cobre (con tornillos y separadores) | `MountingHole:MountingHole_3.2mm_M3` |

Comprueba que las piezas que compres caben en esas huellas (capítulo 5): sobre todo, el diámetro y el paso del electrolítico (los hay de 47 µF y 35 V de varios tamaños), el paso del cerámico y el de las bornas. La ESR del electrolítico búscala en su hoja: el LM2940 pide entre 0,1 y 1 Ω (capítulo 2) y uno de «baja impedancia» de los que propone el capítulo 6 de *Electrónica de potencia* cae dentro. Además:

- Un **disipador** para TO-220 de 10 °C/W o menos, de los que se atornillan a la lengüeta, con tornillo y tuerca M3 y pasta térmica. Quedará por encima del borde de la placa.
- La **carga**: las dos resistencias de 10 Ω y 10 W en paralelo del capítulo 6 de *Electrónica de potencia*, con cables de al menos 0,5 mm² hasta J2.
- **Instrumentos**: fuente de laboratorio con límite de corriente, dos multímetros (uno con escala de 200 mV y resolución de 0,1 mV), termopar con cinta de Kapton, soldador con punta de 2 a 3 mm y estaño.

## Las medidas esperadas

Todos los valores salen de la hoja de datos del LM2940 (capítulo 2), de los cálculos de esta sección y de los del capítulo 6 de *Electrónica de potencia*; ninguno está medido. Lo nuevo de la placa es el cobre: las pistas de entrada y de salida tienen 1,5 mm de ancho y unos 35 mm de largo cada una, y el diseño da sus coordenadas exactas, así que su caída se calcula como en el capítulo 7:

```python
import itertools
import math

RHO, T_CU = 1.72e-8, 35e-6   # cobre a 20 °C y de 35 µm

def r_pista(largo_mm, ancho_mm):
    return RHO * largo_mm * 1e-3 / (ancho_mm * 1e-3 * T_CU)

def largo(puntos):
    return sum(math.dist(a, b) for a, b in itertools.pairwise(puntos))

# La pista de salida, de la patilla OUT de U1 a J2, pasando por C2 y por TP2 (coordenadas en mm)
salida = [(132.54, 106), (136.5, 106), (136.5, 111.5), (136.5, 120), (146, 120), (154, 120)]
print(round(largo(salida), 1), "mm")  # => 35.5 mm
print(round(r_pista(largo(salida), 1.5) * 1000, 1), "mV con 1 A")  # => 11.6 mV con 1 A
print(round(r_pista(largo(salida[:5]), 1.5) * 1000, 1), "mV de U1 a TP2")  # => 9.0 mV de U1 a TP2
```

Unos 12 mV entre la patilla de salida del regulador y la borna, con 1 A: un 0,2 % de los 5 V. La vuelta va por dos planos de masa enteros, con muchísimos cuadrados en paralelo, y su caída es mucho menor (capítulo 9). La pista de entrada mide lo mismo y cae lo mismo, pero ahí da igual: el regulador la absorbe. En cuanto al calentamiento, con la fórmula de IPC-2221 del capítulo 7 una pista exterior de 1,5 mm lleva 1 A con una subida de menos de 1 °C; el ancho no se ha elegido por el calor, sino para que la caída sea pequeña y la pista aguante bien la soldadura y algún descuido.

El piloto es la única carga de la placa cuando no hay nada en J2. Con la salida entre 4,85 y 5,15 V, la resistencia al 5 % y un LED verde que, según su tecnología, cae entre 2 y 3 V (mira la hoja del tuyo):

```python
leds = [(v - vf) / r for v, vf, r in itertools.product((4.85, 5.15), (2.0, 3.0), (950, 1050))]
print(f"{min(leds) * 1000:.1f} a {max(leds) * 1000:.1f} mA")  # => 1.8 a 3.3 mA
```

Todo junto, a 25 °C de ambiente y con 9 V en J1:

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Antes de alimentar: resistencia entre VIN y masa, y entre +5V y masa | ni un cortocircuito ni unos pocos ohmios | sube mientras el óhmetro carga los condensadores |
| Salida en vacío (solo el piloto), entre TP2 y TP3 | 5,00 V | 4,85–5,15 V |
| Corriente del piloto | 2 a 3 mA | 1,8–3,3 mA |
| Corriente de entrada en vacío | unos 13 mA | hasta unos 18 mA (reposo de 10 mA típicos y 15 como máximo, más el piloto) |
| Corriente de entrada con 1 A de carga | 1,03 A | 0,92–1,13 A (capítulo 6 de *Electrónica de potencia*) |
| Caída entre la patilla OUT de U1 y el borne + de J2, con 1 A | 12 mV | 10–14 mV (grueso real del cobre y temperatura) |
| Caída entre la patilla OUT y TP2, con 1 A | 9 mV | 8–11 mV |
| Disipador a los 5 / 10 / 25 minutos con 1 A | 54 / 63 / 68 °C | ±10 °C según el disipador (capítulo 6 de *Electrónica de potencia*) |
| Subida de temperatura de las pistas con 1 A | menos de 1 °C | no se distingue con el termopar |

La corriente de reposo de la tabla del LM2940 está especificada con 5 mA de salida, y el piloto consume algo menos: el regulador funciona igual, pero fuera de las condiciones exactas de la hoja. Si quieres comparar con ella, añade en J2 la resistencia de 1 kΩ del capítulo 6 de *Electrónica de potencia*.

## Etapa 1: el esquema

El esquema de la fuente ya está razonado en el capítulo 4 (valores con su tensión y su tolerancia, las notas de diseño, el PWR_FLAG en la entrada). Para la placa importan tres decisiones más que se toman en el esquema, porque es lo que la placa hereda:

- **Cada símbolo con su huella**, elegida mirando la pieza (la tabla de materiales). El campo `Footprint` es lo único que une el símbolo con el cobre.
- **El símbolo del regulador.** La biblioteca de KiCad 10 no tiene el LM2940. Se usa el del 7805 en TO-220, `Regulator_Linear:LM7805_TO220`, con el valor cambiado, después de comprobar con la hoja de TI que las patillas coinciden: 1 IN, 2 GND y 3 OUT (capítulo 4). La huella que trae ese símbolo, `TO-220-3_Vertical`, sirve tal cual: su taladro de 1,1 mm es el que el capítulo 5 comparó con las patillas del dibujo de TI.
- **Puntos de prueba y taladros como símbolos.** TP1, TP2, TP3 y los taladros H1 a H4 están en el esquema, aunque no sean componentes eléctricos (los taladros ni siquiera tienen pines). Así entran en la netlist, la placa los recibe con las demás huellas y el DRC con paridad comprueba que están. Un taladro dibujado solo en la placa sería invisible para el esquema y para la lista de materiales.

El esquema se genera con la herramienta del libro (capítulo 3). El trozo del regulador y la entrada, del `build.py` del diseño:

```py
    u1 = sch.symbol("Regulator_Linear:LM7805_TO220", "U1", "LM2940CT-5.0", p(36, top),
                    footprint=TO220)
    ...
    # Entrada: J1 → VIN → C1 y la patilla IN de U1. J1 trae la alimentación: PWR_FLAG.
    vin_in, gnd_in = j1.pin("2"), j1.pin("1")
    sch.wire(vin_in, (p(8, 0)[0], vin_in[1]), p(8, top), p(12, top), p(16, top), p(24, top),
             u1.pin("1"))
    sch.wire(p(24, top), c1.pin("1"))
    sch.power("power:PWR_FLAG", p(8, top))
    sch.label("VIN", p(12, top))
```

Una consecuencia de dibujar la borna de entrada girada, con las patillas hacia la derecha: su pin 2 queda arriba, y por eso **en J1 el pin 2 es VIN y el pin 1 es la masa**, mientras que en J2 el pin 1 es +5V. El pin 1 de una huella es el del pad cuadrado, y eso no dice nada de la polaridad: la polaridad la dice la serigrafía, que lleva un `+` y un `−` junto a cada borne. Es exactamente el tipo de detalle que hay que comprobar en la placa, no suponer.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el ERC da error en VIN si se quita el PWR_FLAG, y no en +5V?</summary>

Porque la patilla 1 del símbolo del regulador es de tipo `power_in` y en la red VIN no hay ninguna patilla `power_out`: las de la borna son pasivas. En +5V sí la hay, la patilla 3 del regulador, que es `power_out`. La masa necesita su propio PWR_FLAG por lo mismo: la patilla 2 del regulador es `power_in` y nada en la red de masa es `power_out`. El capítulo 4 tiene el informe de KiCad con esos errores.
</details>

## Etapa 2: la colocación

La colocación decide casi todo lo que la placa hará bien o mal, y se razona pieza a pieza antes de trazar una sola pista. En esta placa, por orden:

1. **El regulador, en el borde y con la lengüeta hacia fuera.** El LM2940 disipa unos 4,3 W y necesita su disipador de 10 °C/W (capítulo 6 de *Electrónica de potencia*). Con el TO-220 de pie en el borde de arriba y la cara metálica hacia fuera, el disipador se atornilla a la lengüeta y queda por encima del borde, sin ocupar placa y sin calentar el electrolítico. La lengüeta está unida a masa (capítulo 2), así que el disipador no necesita aislante.
2. **Los condensadores, pegados al regulador.** La hoja del LM2940, en su apartado de layout, pide los condensadores de entrada y de salida en la misma cara que el regulador, lo más cerca posible, y sus masas devueltas a la patilla de masa por cobre ancho y corto. C1 tiene su pad de VIN a unos 4 mm de la patilla IN, y C2 su pad positivo a unos 6 mm de la patilla OUT. El electrolítico, además, lejos del disipador: el calor acorta su vida.
3. **Las bornas, en los bordes y con la entrada del cable hacia fuera.** La de entrada a la izquierda y la de salida a la derecha, como en el esquema, para que la corriente cruce la placa en un sentido. Una borna que mira hacia dentro obliga a meter el destornillador entre los componentes.
4. **Los puntos de prueba, donde llega la sonda.** TP1 en la pista de entrada, TP2 en la de salida y TP3 en el plano de masa, en la parte de abajo de la placa, con sitio alrededor para la pinza del multímetro.
5. **El piloto y los taladros**, donde molestan menos: el piloto abajo a la derecha, cerca de la salida, y los taladros a 4 mm de cada esquina.

En el `build.py`, la colocación son coordenadas en milímetros, con la placa de (100, 100) a (160, 140):

```py
    pcb.outline_rect(100, 100, 60, 40)
    for n, at in enumerate(((104, 104), (156, 104), (104, 136), (156, 136)), start=1):
        pcb.place(f"H{n}", at).Reference().SetVisible(False)
    pcb.place("U1", (127.46, 106))
    pcb.place("C1", (124, 110), rotation=270)   # pad 1 (VIN) arriba, a 4 mm de IN
    pcb.place("C2", (136.5, 111.5))             # pad 1 (+) a 6 mm de OUT
    pcb.place("J1", (106, 115), rotation=270)   # pad 1 masa, pad 2 VIN
    pcb.place("J2", (154, 120), rotation=90)    # pad 1 +5V, pad 2 masa
```

La primera versión de esta colocación tenía el punto de prueba TP2 encima de la resistencia del piloto, y el comprobador, antes incluso de trazar ninguna pista, lo dijo así (es la salida de `tools/check_designs_kicad.py`, que resume el informe del DRC de KiCad; recorto las líneas repetidas):

```text
== regulated-supply: FALLO
   DRC          error    courtyards_overlap: Courtyards overlap — Footprint R1 @ (138, 130) | Footprint TP2 @ (146, 128)
   DRC          warning  silk_overlap: Silkscreen clearance — Reference field of TP2 @ (146.7, 130.5) | Rectangle of R1 on F.Silkscreen @ (139.81, 128.63)
   DRC          warning  silk_edge_clearance: Silkscreen clipped by board edge — Segment on Edge.Cuts @ (100, 100) | Reference field of H1 @ (104, 99.85)
   SIN CONECTAR error    unconnected_items: Missing connection between items — PTH pad 3 [+5V] of U1 @ (132.54, 106) | PTH pad 1 [+5V] of C2 @ (136, 112)
```

El solape de los patios (los rectángulos que reservan sitio a cada pieza, capítulo 5) es un error de verdad: las dos piezas no caben ahí. La referencia de los taladros salía fuera de la placa, y como en un taladro no aporta nada, se oculta (el `SetVisible(False)` de arriba). Y las conexiones que faltan son lo esperado antes de rutar: son el *ratsnest*, las líneas que dicen qué pads tienen que unirse.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no pegar el electrolítico al disipador, si así queda todo más compacto?</summary>

Porque la vida de un electrolítico depende mucho de su temperatura: las hojas de los fabricantes dan una vida en horas a su temperatura máxima (85 o 105 °C) y explican cómo crece al bajar de ella. El disipador llega a unos 70 °C en esta fuente, y un electrolítico tocándolo estaría a casi esa temperatura todo el tiempo, en lugar de a la del aire. Unos milímetros de separación y el aire en medio cuestan poco. Además, su ESR cambia con la temperatura, y la estabilidad del LM2940 depende de ella (capítulo 2).
</details>

## Etapa 3: el rutado

Con las piezas en su sitio, el rutado de esta placa son ocho pistas en la cara superior y dos planos de masa:

```py
    pcb.connect(("J1", "2"), ("TP1", "1"), width=POWER)
    pcb.connect(("TP1", "1"), ("C1", "1"), through=[(118, 120.08), (118, 110)], width=POWER)
    pcb.connect(("C1", "1"), ("U1", "1"), through=[(124, 106)], width=POWER)
    pcb.connect(("U1", "3"), ("C2", "1"), through=[(136.5, 106)], width=POWER)
    pcb.connect(("C2", "1"), ("TP2", "1"), through=[(136.5, 120)], width=POWER)
    pcb.connect(("TP2", "1"), ("J2", "1"), width=POWER)
    pcb.track([(138, 120), pcb.pad("R1", "1")], net="+5V", width=0.5)
    pcb.connect(("R1", "2"), ("D1", "2"), through=[(148.16, 134)], width=0.5)
    pcb.zone("GND", "F.Cu", clearance=0.5)
    pcb.zone("GND", "B.Cu", clearance=0.5)
```

`POWER` vale 1,5 mm. Las decisiones:

- **La corriente entra por C1 antes de llegar al regulador, y sale por C2 antes de ir a la borna.** El orden de los pads en la pista importa: el condensador hace su trabajo donde la pista pasa por él, no colgado de una rama.
- **Las pistas de potencia, de 1,5 mm.** La fórmula de IPC-2221 pide bastante menos para 1 A (capítulo 7), pero el ancho sale casi gratis en una placa con este espacio, y reduce la caída y el calentamiento.
- **Las del piloto, de 0,5 mm**, el ancho por defecto de las reglas del libro: llevan 3 mA.
- **Masa en las dos caras.** Un plano de masa en la cara inferior, entero, y otro en la superior, que rellena todo lo que dejan las pistas. Como todos los pads son pasantes, cada pad de masa toca los dos planos, y no hace falta trazar ni una pista de masa. La vuelta de la corriente encuentra un camino ancho y corto desde J2 hasta la patilla 2 del regulador y de ahí a J1, y las masas de C1 y C2 quedan unidas a esa patilla por cobre ancho, como pide la hoja.
- **Separación de 0,5 mm entre los planos y lo demás**, el doble de la mínima de las reglas. En una placa que se va a soldar a mano, la separación generosa evita puentes de estaño entre un pad y el plano.

![Dos vistas de las caras de cobre de la placa regulated-supply. Arriba, la cara superior (F.Cu) vista desde arriba, con la serigrafía: las pistas de VIN y de +5 V, de 1,5 mm, rodeadas de su separación, y el resto de la cara cubierto por el plano de masa; los pads de masa (los de J1 y J2 marcados con −, el de C1 de abajo, el negativo de C2, el cátodo de D1 y TP3) se unen al plano con alivios térmicos de cuatro radios. Abajo, la cara inferior (B.Cu), vista también desde arriba, a través de la placa: un plano de masa entero, sin pistas, con los taladros de todos los pads; los pads que no son de masa tienen un anillo de separación alrededor y los de masa se unen al plano con alivios térmicos.](figures/06-supply-layers.svg "Las dos caras de cobre: pistas y plano arriba, plano entero abajo")

Los pads de masa no se unen a los planos por todo su contorno, sino por cuatro puentes estrechos: son los **alivios térmicos** (*thermal reliefs*). Un pad unido por todo su borde a dos planos de cobre tiene una salida de calor enorme, y el soldador no consigue calentarlo lo bastante para que el estaño moje bien. Los puentes de este diseño son de 0,5 mm de ancho y de largo (el `thermal_bridge_width` y el `thermal_gap` del fichero), y eléctricamente son despreciables, como se comprueba en la avería.

<details class="ej" markdown="1">
<summary>Pista: ¿no sería mejor la masa por una pista ancha, para que «no se mezclen» las corrientes?</summary>

En esta placa no hay nada que separar: toda la corriente de masa es la de la carga y la del regulador, y va de J2 a J1 pasando por la patilla 2 de U1. Un plano le da a esa corriente el camino de menos resistencia y, sobre todo, de menos inductancia, que es el que sigue por debajo de la pista de ida (capítulo 9). Una pista de masa ancha funcionaría, pero con más resistencia y un lazo más grande. Lo de separar masas tiene sentido en placas con partes sensibles y corrientes ruidosas, y aun así casi siempre se resuelve colocando bien las piezas sobre un plano entero (capítulos 9 y 20).
</details>

## Etapa 4: las comprobaciones

Con la placa terminada, toca pasar las dos comprobaciones de KiCad con las reglas del libro (separaciones y anchos de 0,25 mm, anillo de 0,15 mm, medio milímetro de cobre al borde; capítulo 3). Estas son las salidas de KiCad 10.0.9 para el diseño final. El ERC del esquema:

```text
$ kicad-cli sch erc -o erc.rpt regulated-supply.kicad_sch
Found 0 violations
Saved ERC Report to erc.rpt
```

Y el DRC de la placa, rellenando las zonas y comparándola con el esquema:

```text
$ kicad-cli pcb drc --schematic-parity --refill-zones -o drc.rpt regulated-supply.kicad_pcb
Found 0 violations
Found 0 unconnected items
Found 0 schematic parity issues
Saved DRC Report to drc.rpt
```

Cero en todo. Recuerda lo que eso significa (capítulo 3): las conexiones son coherentes con los tipos de los pines, la geometría cumple las reglas, todo lo que debe estar unido lo está y la placa corresponde al esquema. No dice que el regulador tenga las patillas en ese orden (lo comprobaste tú en la hoja), que la huella del electrolítico sea la de tu condensador (lo compruebas tú con la pieza) ni que el disipador quepa. Antes de mandar a fabricar, una última revisión a ojo, con la placa en el visor 3D de KiCad o impresa a escala 1:1 en papel y con las piezas encima (capítulo 5):

- ¿Las bornas miran hacia fuera? ¿Hay sitio para el destornillador?
- ¿El `+` y el `−` de la serigrafía están junto al borne que toca?
- ¿El disipador, atornillado a la lengüeta, choca con algo? ¿Tapa algún taladro?
- ¿Las patillas del TO-220 entran en los agujeros?

<details class="ej" markdown="1">
<summary>Pista: el DRC sale limpio, pero ¿qué pasaría si la placa la fabrica alguien con una separación mínima de 0,3 mm?</summary>

El DRC comprueba contra las reglas que tiene el proyecto, no contra las del fabricante. Si las reglas del proyecto dicen 0,25 mm y el fabricante pide 0,3, puede haber sitios de la placa con 0,25 a 0,3 mm de separación que el DRC da por buenos y el fabricante no. Lo correcto es copiar las reglas del fabricante en el proyecto (en la configuración de la placa, o con un fichero de reglas) y volver a pasar el DRC. En esta placa no cambiaría nada, porque los planos van a 0,5 mm de todo y las pistas están muy separadas, pero eso hay que comprobarlo, no suponerlo.
</details>

## Etapa 5: la salida a fabricación

Un fabricante de placas no recibe el `.kicad_pcb`: recibe un fichero **Gerber** por capa y uno de **taladros**. Con `kicad-cli`, las capas que hacen falta para una placa de dos caras sin pasta (todo es pasante):

```text
$ kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o fab/ regulated-supply.kicad_pcb
$ kicad-cli pcb export drill -o fab/ regulated-supply.kicad_pcb
$ ls -1 fab
regulated-supply-B_Cu.gbl
regulated-supply-B_Mask.gbs
regulated-supply-B_Silkscreen.gbo
regulated-supply-Edge_Cuts.gm1
regulated-supply-F_Cu.gtl
regulated-supply-F_Mask.gts
regulated-supply-F_Silkscreen.gto
regulated-supply-job.gbrjob
regulated-supply.drl
```

El de taladros es el más fácil de leer, y conviene leerlo antes de pedir. Este es el que genera KiCad 10.0.9 para esta placa, entero:

```text
M48
; DRILL file KiCad 10.0.9 date 2026-12-26T14:54:39
; FORMAT={-:-/ absolute / metric / decimal}
; #@! TF.CreationDate,2026-12-26T14:54:39+01:00
; #@! TF.GenerationSoftware,Kicad,Pcbnew,10.0.9
; #@! TF.FileFunction,MixedPlating,1,2
FMAT,2
METRIC
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T1C0.800
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T2C0.900
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T3C1.000
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T4C1.100
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T5C1.300
; #@! TA.AperFunction,NonPlated,NPTH,ComponentDrill
T6C3.200
%
G90
G05
T1
X124.0Y-110.0
X124.0Y-115.0
X136.5Y-111.5
X138.0Y-128.0
X139.0Y-111.5
X148.16Y-128.0
T2
X145.62Y-134.0
X148.16Y-134.0
T3
X114.0Y-120.08
X124.0Y-130.0
X146.0Y-120.0
T4
X127.46Y-106.0
X130.0Y-106.0
X132.54Y-106.0
T5
X106.0Y-115.0
X106.0Y-120.08
X154.0Y-114.92
X154.0Y-120.0
T6
X104.0Y-104.0
X104.0Y-136.0
X156.0Y-104.0
X156.0Y-136.0
M30
```

La cabecera declara cada **herramienta** (`T1C0.800` es la broca 1, de 0,8 mm) y si sus agujeros son metalizados (`Plated,PTH`) o no (`NonPlated,NPTH`); después vienen las coordenadas de cada agujero, agrupadas por broca, en milímetros (`METRIC`). Se reconoce cada pieza: los 1,1 mm del TO-220 (`T4`, tres agujeros en fila a 2,54 mm), los 1,3 mm de las bornas (`T5`), los bucles de prueba de 1 mm (`T3`) y los cuatro taladros de M3 sin metalizar (`T6`). Y fíjate en las Y: **negativas**. El fichero de taladros usa la Y hacia arriba, al contrario que el `.kicad_pcb`; el agujero del pad 1 de C1, que en la placa está en (124, 110), aquí está en (124, −110). Para el fabricante da igual, porque los Gerber usan el mismo convenio, pero si algún día procesas estos ficheros con un programa propio, es la primera trampa.

Un recuento rápido, con los datos del fichero:

```python
taladros = {0.8: 6, 0.9: 2, 1.0: 3, 1.1: 3, 1.3: 4}   # mm: agujeros metalizados
sin_metalizar = {3.2: 4}
print(sum(taladros.values()), "metalizados y", sum(sin_metalizar.values()), "sin metalizar")  # => 18 metalizados y 4 sin metalizar
print(len(taladros) + len(sin_metalizar), "brocas")  # => 6 brocas
print(min(taladros), "mm el más pequeño")  # => 0.8 mm el más pequeño
```

Dieciocho agujeros metalizados, el más fino de 0,8 mm (los de C1, C2 y R1): muy lejos del taladro mínimo de cualquier fabricante de prototipos, que el capítulo 21 explica cómo comprobar junto con el resto de los Gerber. Para pedir la placa, se comprimen los ficheros de `fab/` en un zip y se suben a la web del fabricante, que suele enseñar una vista previa de cada capa: mírala entera antes de pagar.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no hay fichero de pasta (F.Paste) en la lista de capas?</summary>

Porque la pasta de soldar solo se usa en las piezas de montaje superficial: se imprime con una plantilla sobre los pads SMD antes de colocar las piezas (capítulo 23). En una placa toda de agujero pasante no hay pads SMD, la capa de pasta está vacía y no hace falta mandarla. Si la mandas, no pasa nada: es un fichero sin nada dibujado.
</details>

## Etapa 6: montaje y medidas

Si has fabricado la placa (o has montado lo mismo en una placa perforada siguiendo la colocación), el montaje va **de lo más bajo a lo más alto**, para que cada pieza se apoye sobre la mesa al darle la vuelta a la placa: R1, C1, el LED, los bucles de prueba, C2 (fíjate en la polaridad: el pad cuadrado y el `+` de la serigrafía son el positivo), las bornas y, al final, el regulador atornillado ya a su disipador con pasta térmica, para que las patillas no carguen con el peso. Corta las patillas sobrantes por la cara de soldadura.

Antes de alimentar:

1. Mira con lupa cada soldadura de las caras: brillante y cóncava, sin bolas ni puentes al plano.
2. Con el óhmetro, entre el `+` y el `−` de J1, y entre el `+` y el `−` de J2: no debe haber un cortocircuito. La lectura subirá mientras el óhmetro carga los condensadores.

Después, por etapas, como en el capítulo 24:

1. **Sin carga.** Fuente a 9 V con 50 mA de límite, a J1 respetando la polaridad. El piloto se enciende. Mide la salida entre TP2 y TP3 y la corriente de entrada: unos 5,00 V y unos 13 mA.
2. **Con 1 A.** Apaga, conecta la carga de 5 Ω a J2, sube el límite a 1,3 A y enciende. Mide enseguida la corriente de entrada (1,03 A) y la salida en TP2.
3. **La caída en el cobre.** Con el multímetro en la escala de 200 mV, una punta en la patilla OUT del regulador (por la cara de soldadura) y la otra en el tornillo del `+` de J2: unos 12 mV. Y entre OUT y TP2, unos 9. Es la pista de la etapa 3 medida directamente: cada milímetro de cobre de 1,5 mm cae unos 0,33 mV con 1 A.
4. **El calor.** El termopar en el disipador, cada minuto durante 25 minutos, como en el capítulo 6 de *Electrónica de potencia*. Pasa también el termopar por las pistas de potencia: no se distinguen del resto de la placa.

<details class="ej" markdown="1">
<summary>Pista: entre OUT y J2 mido 40 mV, no 12</summary>

El cobre de la placa no puede caer tanto: haría falta una pista tres veces más fina o tres veces más larga. Busca una resistencia de más en el camino: la soldadura del pad del `+` de J2 o la del pad 3 del regulador (mídelas por separado: de la patilla al pad, por la cara de componentes, y del pad a la pista), o el propio tornillo de la borna mal apretado (mide del tornillo al pad). Una unión de 30 mΩ es una soldadura fría o un tornillo flojo, y con 1 A disipa 30 mW en un punto: con el tiempo, empeora.
</details>

## Avería

Un compañero ha hecho su versión de la placa. Como le parecía que los alivios térmicos eran «puentes estrechos por los que no puede pasar 1 A», cambió las dos zonas de masa a conexión sólida (en el fichero, sus zonas pasan de `(connect_pads` a `(connect_pads yes`), y los pads de masa quedan unidos a los dos planos por todo su contorno. Soldó con un soldador de punta fina. La placa funciona, pero con la carga de 1 A mide:

- Entre TP2 y TP3: 5,00 V.
- Entre los tornillos de J2: 4,85 V.
- Entre el tornillo del `−` de J2 y TP3: 0,15 V.
- Al cabo de unos minutos, el borne del `−` de J2 está más caliente que el del `+`, y su soldadura se ve gris y granulada.

¿Qué pasa? ¿Tenía razón con los alivios térmicos?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Los 0,15 V están entre el `−` de J2 y el plano de masa: en la **soldadura del pad de masa de J2**. Es una soldadura fría, y la causa es justo el cambio: un pad unido por todo su contorno a dos planos de cobre se lleva el calor del soldador hacia los planos, la punta fina no da potencia suficiente, el estaño no llega a mojar el pad y la patilla queda pegada por una costra con mucha resistencia de contacto. El aspecto gris y granulado es el de una soldadura que no ha llegado a fundir bien.

Las cuentas:

```python
v_junta, i = 0.15, 1.0
print(round(v_junta / i * 1000), "mΩ en la soldadura")  # => 150 mΩ en la soldadura
print(round(v_junta * i * 1000), "mW en un punto")  # => 150 mW en un punto
# Los alivios del diseño: cuatro puentes por cara de 0,5 mm de ancho y 0,5 mm de largo
r_puente = 1.72e-8 * 0.5e-3 / (0.5e-3 * 35e-6)
print(round(r_puente * 1000, 2), "mΩ cada puente")  # => 0.49 mΩ cada puente
print(round(r_puente / 8 * 1000, 3), "mΩ los ocho en paralelo")  # => 0.061 mΩ los ocho en paralelo
```

La soldadura mala tiene 150 mΩ, y los alivios que quitó tenían, los ocho en paralelo (cuatro en cada cara), unas **seis centésimas de miliohmio**: dos mil quinientas veces menos. Cada puente es un cuadrado de cobre de 35 µm, medio miliohmio, y lleva un octavo de amperio; con la fórmula de IPC-2221, un puente de 0,5 mm aguantaría por sí solo 1 A con una subida de pocos grados aunque fuera una pista larga (capítulo 7), y es tan corto que el calor se le escapa por los dos lados. No tenía razón: el estrangulamiento eléctrico de un alivio térmico es despreciable, y lo que hace es ayudar a soldar.

La caída de la salida se explica entera: 5,00 V entre TP2 y TP3, menos 0,15 V en la junta y unos 3 mV en la pista de TP2 a J2, da los 4,85 V de la borna. La junta disipa 150 mW en un punto, y por eso ese borne está más caliente; con los ciclos de calor, una soldadura así empeora y acaba abriéndose.

Arreglos: volver a los **alivios térmicos** en las zonas y rehacer la soldadura con una punta más gruesa y la temperatura adecuada, quitando primero el estaño viejo. Si de verdad hiciera falta más sección de cobre hacia el plano (no es el caso con 1 A), se ensanchan los puentes del alivio o se ponen más, en lugar de quitarlos. Moraleja: una regla del diseño que parece una pega suele tener detrás un problema de fabricación o de montaje, y antes de quitarla hay que hacer la cuenta.
</details>

## Para ir más allá

- **Protección contra la polaridad invertida.** La hoja del LM2940 dice que soporta −15 V de continua en la entrada como mínimo (con una carga de 100 Ω), pero lo que haya en la salida no tiene por qué. Añade al esquema un diodo Schottky en serie con la entrada y recalcula con la hoja del diodo: su caída con 1 A se suma a la del regulador, y la entrada mínima para regular (6,25 V con 1 A, según la hoja del LM2940) sube con ella. Compáralo con un diodo en paralelo inverso y un fusible.
- **La versión de montaje superficial.** Cambia el TO-220 por el LM2940 en SOT-223 (la huella del capítulo 5) y el disipador por cobre de la placa. Antes, calcula con el capítulo 19 cuánto cobre haría falta para disipar 4,3 W, y comprueba si cabe en 60 por 40 mm (spoiler: no; baja la entrada o la corriente).
- **Mide la caída con más resolución.** Cambia en el `build.py` el ancho de la pista de salida a 0,5 mm, regenera, recalcula la caída con la función de la sección de medidas y, si fabricas las dos versiones, compáralas.
- **Paneliza.** Pon dos copias de la placa en un mismo diseño y prepara los ficheros como si fueran una sola placa: mira cómo cambian los Gerber y el fichero de taladros (capítulo 21).

## Solución

<details class="ej" markdown="1">
<summary>El diseño, los cálculos y por qué sale cada valor</summary>

**El diseño.** Está en `books/pcb/designs/regulated-supply/build.py` y pasa el comprobador del libro: ERC sin errores ni avisos, DRC con paridad sin infracciones ni pads sin conectar, y Gerber y taladros exportados sin errores. Las salidas de la etapa 4 son las de KiCad 10.0.9.

**La caída en el cobre.** La pista de salida mide 35,5 mm desde la patilla OUT hasta el pad de J2, con 1,5 mm de ancho y 35 µm de grueso: 35,5/1,5 ≈ 24 cuadrados de 0,49 mΩ, 11,6 mΩ y 11,6 mV con 1 A. Hasta TP2 son 27,5 mm, 9,0 mV. El margen de la tabla cubre el grueso real del cobre acabado (que no es exactamente 35 µm, capítulo 7) y la temperatura de la pista; la caída en las soldaduras de los dos extremos se suma, y en una soldadura buena es de pocos miliohmios.

**La vuelta.** Por los dos planos de masa, de J2 a la patilla 2 del regulador y de ahí a J1. Su caída no se ha calculado porque es mucho menor que la de la ida: el plano es mucho más ancho que la pista y hay dos en paralelo. Si quieres comprobarlo, mide entre el `−` de J2 y TP3: unos pocos milivoltios con 1 A.

**El piloto.** Entre 1,8 y 3,3 mA según la tensión del LED, la tolerancia de R1 y la de la salida. Disipa en R1 unos milivatios: la resistencia de ¼ W va sobrada (capítulo 4).

**Las corrientes de entrada.** Sin carga, la de reposo del regulador (10 mA típicos, 15 como máximo a 25 °C con 5 mA de salida, según la hoja) más la del piloto: unos 13 mA. Con 1 A, la de la carga más unos 30 mA de reposo: 1,03 A, entre 0,92 y 1,13 A con las tolerancias (el cálculo es el del capítulo 6 de *Electrónica de potencia*).

**El calor.** El regulador disipa unos 4,3 W, que van a su disipador por la lengüeta: el circuito térmico, la simulación y las temperaturas son las del capítulo 6 de *Electrónica de potencia*, porque el regulador, el disipador y la carga son los mismos. La placa no participa en la disipación: el disipador está fuera de ella y las pistas suben menos de 1 °C (IPC-2221, capítulo 7).

### Detalles que merece la pena mirar

- El regulador en el borde con la lengüeta hacia fuera resuelve a la vez el disipador, el espacio y el calor del electrolítico: la colocación es la mitad del diseño de una placa.
- Puntos de prueba y taladros en el esquema: lo que no está en el esquema no está en la netlist, y lo que no está en la netlist no lo comprueba nadie.
- En J1 el pad cuadrado es la masa y en J2 es el positivo. El pin 1 es una numeración, no una polaridad: la serigrafía lo dice, y es lo primero que se mira al conectar.
- Los alivios térmicos no estorban a la corriente y ayudan a soldar; la caída de la placa entera en la salida es de unos 12 mV, y la de una soldadura mala puede ser diez veces más.
- El fichero de taladros tiene la Y al revés que la placa: cada formato tiene sus convenios.
</details>
