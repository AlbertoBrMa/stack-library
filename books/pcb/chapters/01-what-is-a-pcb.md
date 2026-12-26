# Qué es una placa de circuito impreso

En los libros anteriores, los circuitos vivían en una protoboard: cables de colores, contactos de muelle y componentes que se pinchan y se quitan. Para aprender es perfecto. Para que algo funcione durante años, quepa en una caja y se pueda fabricar cien veces igual, no sirve. Los contactos de la protoboard se aflojan y añaden resistencia, sus tiras paralelas forman condensadores de unos pocos picofaradios, cada cable es una antena y un lazo, y nadie puede montar otra igual a partir de una foto. La **placa de circuito impreso** (PCB, de *printed circuit board*) resuelve todo eso a la vez: las conexiones dejan de ser cables y pasan a ser cobre pegado a una lámina aislante, dibujado con la precisión de una fotografía y repetible hasta el infinito.

Pero esa misma precisión cambia la pregunta. En una protoboard, un cable es «un cable». En una placa, cada conexión tiene un ancho, un grueso, una capa y un camino, y todo eso son decisiones de diseño con consecuencias eléctricas: resistencia, inductancia, acoplamiento con la pista de al lado, calor. Este libro trata de esas decisiones. En este primer capítulo verás de qué está hecha una placa, cómo se fabrica, qué diferencia a un componente de agujero pasante de uno de montaje superficial, cuál es el camino que lleva de un esquema a los ficheros que recibe el fabricante y, al final, el mapa del libro.

## De qué está hecha una placa

Una placa de dos caras, la más común en prototipos y en aparatos sencillos, es un sándwich de cuatro materiales:

- **El sustrato**: una lámina rígida y aislante. Casi siempre es **FR-4**, un tejido de fibra de vidrio impregnado de resina epoxi con un retardante de llama (la «FR» viene de *flame retardant*). El vidrio da rigidez y estabilidad dimensional; la resina lo pega todo y es la que se ablanda con el calor. El grueso estándar es 1,6 mm, aunque se fabrican más finas y más gruesas.
- **El cobre**: una lámina pegada a cada cara del sustrato, de la que se elimina químicamente todo lo que no sea pista, almohadilla o plano. Su grueso se da en **onzas por pie cuadrado**: una onza son unas 35 µm (el capítulo 7 hace la cuenta y calcula la resistencia que eso supone).
- **La máscara de soldadura** (*solder mask*): una laca, normalmente verde, que cubre el cobre salvo donde se va a soldar. Evita que el estaño haga puentes entre pistas cercanas al soldar, protege el cobre de la oxidación y aísla un poco (poco: no es un aislante de seguridad).
- **La serigrafía** (*silkscreen*): la tinta, normalmente blanca, con las referencias de los componentes (R1, U3), su contorno, la polaridad y cualquier texto útil para montar y reparar.

Y un quinto ingrediente que no se ve a simple vista: el **acabado** de las almohadillas. El cobre desnudo se oxida en semanas y una almohadilla oxidada suelda mal, así que lo que queda al aire se recubre. Los acabados más habituales son el **HASL** (*hot air solder leveling*: la placa se sumerge en estaño fundido y un chorro de aire caliente quita el sobrante; con plomo o sin él), el **ENIG** (níquel químico con una capa finísima de oro por inmersión: plano, dorado y bueno para componentes de paso fino) y el **OSP** (un recubrimiento orgánico que se evapora al soldar). Se distinguen a simple vista: el HASL brilla como el estaño y su superficie es algo irregular; el ENIG es dorado y perfectamente plano.

La placa de dos capas de referencia del libro, con la que se harán todas las cuentas, tiene **1,6 mm de FR-4 con 35 µm de cobre en cada cara**, lo que deja unos 1,53 mm de dieléctrico entre caras, con una permitividad relativa `εr = 4,5`. Son valores típicos, que muchos fabricantes ofrecen como opción estándar; el capítulo 8 la presenta junto con su hermana de cuatro capas.

![Corte de una placa de dos capas, sin escala. En el centro, el sustrato de FR-4 de 1,6 mm. Encima y debajo, el cobre de 35 µm de cada cara, y sobre él la máscara de soldadura, que lo cubre todo salvo las almohadillas. A la izquierda, un componente de agujero pasante: su patilla atraviesa un taladro metalizado, cuyo barril de cobre une las dos caras, y la soldadura rellena el agujero y forma un menisco en cada cara. En el centro, una vía: un taladro metalizado pequeño, tapado por la máscara, que une una pista de arriba con una de abajo. A la derecha, un componente de montaje superficial apoyado en dos almohadillas de la cara de arriba, con la soldadura en sus extremos. Sobre la máscara, la serigrafía con la referencia R1. Las almohadillas al aire llevan el acabado.](figures/01-board-cross-section.svg "Una placa de dos capas por dentro: sustrato, cobre, máscara, serigrafía, un taladro metalizado con un componente de agujero pasante, una vía y un componente de montaje superficial")

### Las capas como condensador

Dos caras de cobre separadas por un aislante son un condensador. No es un detalle académico: es la capacidad que tiene una pista con respecto al plano de masa de la otra cara, y la que ayuda a desacoplar una alimentación cuando hay dos planos enfrentados (capítulo 10). Con el condensador plano de *Circuitos*, `C = ε0·εr·A/d`:

```python
E0 = 8.8541878128e-12  # F/m

def c_placa_pf(ancho_mm, alto_mm, er=4.5, d=1.53e-3):
    """Capacidad entre dos caras de cobre enfrentadas, en pF."""
    area = ancho_mm * alto_mm * 1e-6
    return E0 * er * area / d * 1e12

print(round(c_placa_pf(50, 50), 1), "pF")  # => 65.1 pF
print(round(c_placa_pf(100, 100)), "pF")  # => 260 pF
print([round(c_placa_pf(100, 100, er)) for er in (4.2, 4.8)])  # => [243, 278]
```

Una placa entera de 5 × 5 cm con las dos caras de cobre tiene unos 65 pF entre caras; una de 10 × 10 cm, unos 260. La última línea anticipa algo que el libro repetirá a menudo: la `εr` del FR-4 no es un número fijo (depende de la proporción de vidrio y resina, y baja algo con la frecuencia), así que el mismo cálculo da entre 243 y 278 pF según el material. Para potencias y desacoplos basta el valor típico; para impedancias controladas (capítulo 13) se usa el del fabricante.

## Agujero pasante y montaje superficial

Los componentes se unen a la placa de dos maneras:

- **De agujero pasante** (THT, *through-hole technology*): la patilla atraviesa un taladro y se suelda por la cara opuesta (o, si el agujero está metalizado, la soldadura sube por dentro y moja las dos caras). Son los componentes de la protoboard: resistencias axiales, condensadores electrolíticos radiales, circuitos integrados en DIP, reguladores en TO-220, conectores. Se sueldan con un soldador cualquiera o, en fábrica, con una ola de estaño fundido.
- **De montaje superficial** (SMD, *surface-mount device*): el componente se apoya sobre almohadillas de una cara y se suelda en ellas, sin taladro. En fábrica, una plantilla deposita pasta de soldadura en las almohadillas, una máquina coloca los componentes y un horno funde la pasta (*reflow*, capítulo 23).

La diferencia de tamaño es enorme. El **patio** (*courtyard*) de una huella es el rectángulo que reserva para sí el componente, con su margen, y que no puede solaparse con el de otro (capítulo 5). Los de las huellas oficiales de KiCad 10 para una resistencia axial de ¼ W tumbada, con 7,62 mm entre patillas, y para resistencias SMD de los tamaños 0805, 0603 y 0402:

```python
patio = {"axial 0207": (9.72, 3.00), "0805": (3.36, 1.90),
         "0603": (2.96, 1.46), "0402": (1.86, 0.94)}
for nombre, (a, b) in patio.items():
    print(f"{nombre:10s} {a * b:6.2f} mm²")
print(round(9.72 * 3.00 / (2.96 * 1.46), 1))  # => 6.7
```

```text
axial 0207  29.16 mm²
0805         6.38 mm²
0603         4.32 mm²
0402         1.75 mm²
```

Una 0603 ocupa casi siete veces menos que la axial, y además no ocupa la otra cara: debajo de un componente SMD puede pasar una pista o seguir un plano de masa, mientras que cada taladro de un THT perfora las dos caras. Los nombres 0805, 0603 y 0402 son el tamaño del cuerpo en centésimas de pulgada (0603: 0,06 × 0,03 in, que son 1,6 × 0,8 mm; en la nomenclatura métrica, 1608). Ojo con esa doble nomenclatura: una «0603» métrica es una 0201 imperial, mucho más pequeña.

![Vista en planta, a escala y una debajo de otra, de los patios de cuatro huellas de resistencia de las bibliotecas de KiCad 10, dibujados con línea discontinua, cada uno con sus dos almohadillas de cobre. La axial 0207 tumbada, con 7,62 mm entre patillas, mide 9,72 por 3,00 mm (29,2 mm²) y tiene dos almohadillas redondas de 1,6 mm con un taladro de 0,8 mm. La 0805 mide 3,36 por 1,90 mm (6,4 mm²); la 0603, 2,96 por 1,46 mm (4,3 mm²); y la 0402, 1,86 por 0,94 mm (1,7 mm²); las tres tienen dos almohadillas rectangulares sin taladro. Una regla de 5 mm da la escala.](figures/01-footprint-sizes.svg "Patios de la misma resistencia en agujero pasante y en tres tamaños SMD, a escala")

¿Por qué sigue habiendo THT? Porque aguanta esfuerzos mecánicos (un conector que se enchufa mil veces, un componente pesado como un transformador o un disipador), porque hay componentes de potencia que solo existen así y porque se suelda a mano sin herramientas especiales. Por eso la primera placa del libro (capítulo 6), una fuente regulada con un TO-220 atornillado a un disipador, es toda de agujero pasante, y las siguientes mezclan las dos técnicas: SMD para casi todo y THT para conectores y piezas grandes.

## Cómo se fabrica una placa de dos caras

Conocer el proceso explica casi todas las reglas de diseño que impone un fabricante: por qué hay un ancho mínimo de pista, un anillo mínimo alrededor de un taladro o una separación mínima entre el cobre y el borde. Una secuencia típica para una placa de dos caras con agujeros metalizados es esta (cada fabricante tiene sus variantes, y las cifras de cada paso son suyas, no universales):

1. **Material de partida**: un panel grande de FR-4 con cobre en las dos caras. El fabricante no hace tu placa sola, sino muchas copias, o las placas de varios clientes, en el mismo panel.
2. **Taladrado**: una máquina de control numérico hace todos los agujeros, los de los componentes y los de las vías, con brocas de varios diámetros.
3. **Metalizado de los agujeros**: las paredes del taladro son vidrio y resina, que no conducen. Primero se deposita químicamente una capa muy fina de cobre sobre todo el panel, paredes incluidas, y después se engorda por electrólisis hasta unas veinte micras. Ese tubo de cobre es el **barril** que une las dos caras (capítulo 8).
4. **Imagen de las pistas**: se cubre el panel con una película fotosensible, se expone con el dibujo de cada capa (el que sale de los ficheros Gerber) y se revela. Lo que queda protegido o al aire decide qué cobre se queda.
5. **Grabado**: un ataque químico disuelve el cobre que no forma parte del dibujo. El ataque no es perfectamente vertical: también se come un poco por debajo de los bordes, y por eso una pista sale algo más estrecha que en el diseño y con sección de trapecio (capítulo 7). De ahí sale el ancho mínimo de pista y de separación que admite cada proceso.
6. **Máscara de soldadura**: se aplica sobre todo el panel, se expone con el dibujo de sus aberturas y se revela, dejando al aire solo las almohadillas. Como el registro entre la máscara y el cobre no es perfecto, las aberturas se dibujan algo mayores que las almohadillas (capítulo 5).
7. **Acabado** de las almohadillas al aire (HASL, ENIG…).
8. **Serigrafía**, con tinta, hoy muchas veces impresa por chorro como una impresora.
9. **Contorno**: una fresadora recorta cada placa del panel (o se marca con cortes en V para separarlas a mano después).
10. **Prueba eléctrica**: unas puntas móviles (*flying probe*) o una cama de agujas comprueban que cada red tiene continuidad y que no toca a ninguna otra. Para eso, el fabricante usa la lista de redes que acompaña a los Gerber modernos o la reconstruye a partir de ellos.

![Diagrama de flujo de la fabricación de una placa de dos caras, en diez pasos de arriba abajo, cada uno con la regla de diseño que nace de él: panel de FR-4 con cobre; taladrado (taladro mínimo); metalizado de los agujeros (relación de aspecto y anillo mínimo); imagen de las pistas y grabado del cobre (ancho y separación mínimos); máscara de soldadura (margen de la máscara y puente mínimo entre aberturas); acabado de las almohadillas (el que se elija: HASL, ENIG, OSP…); serigrafía (alto y grosor mínimos del texto); contorno, fresado o con cortes en V (separación del cobre al borde); y prueba eléctrica (que usa la lista de redes).](figures/01-fab-steps.svg "Los pasos de fabricación de una placa de dos caras y la regla de diseño que nace de cada uno")

Dos de esas reglas se pueden razonar ya. La primera es la **relación de aspecto** del taladro: el cociente entre el grueso de la placa y el diámetro del agujero. El baño de metalizado tiene que entrar y circular por dentro del agujero, y cuanto más estrecho y largo es, peor llega al centro:

```python
grueso = 1.6
for taladro in (0.8, 0.4, 0.3, 0.2):
    print(f"{taladro} mm: {grueso / taladro:.1f} a 1")
```

```text
0.8 mm: 2.0 a 1
0.4 mm: 4.0 a 1
0.3 mm: 5.3 a 1
0.2 mm: 8.0 a 1
```

Cada fabricante publica la relación máxima que garantiza en su proceso estándar y el taladro mínimo que ofrece; bajar de ahí suele costar dinero o no ser posible. Por eso las reglas por defecto del libro usan vías de 0,4 mm de taladro, cómodas para cualquier fabricante de prototipos (capítulo 3).

La segunda es el aprovechamiento del **panel**. Cuánto te cobran depende en buena parte de cuánto panel ocupa tu placa. Con un panel de trabajo hipotético de 300 × 250 mm, 10 mm de borde y 2 mm entre placas (las medidas reales las fija cada fabricante):

```python
def placas_por_panel(panel, placa, borde=10.0, separacion=2.0):
    util = [p - 2 * borde for p in panel]
    n = [int((u + separacion) // (l + separacion)) for u, l in zip(util, placa)]
    return n[0] * n[1]

n = placas_por_panel((300, 250), (50, 50))
print(n, "placas;", f"{n * 50 * 50 / (300 * 250):.0%} del panel")  # => 20 placas; 67% del panel
print(placas_por_panel((300, 250), (55, 55)))  # => 16
```

Cinco milímetros más por lado y caben cuatro placas menos: un 20 % más caro cada una. Por eso los fabricantes de prototipos baratos tienen un precio fijo hasta cierto tamaño (por ejemplo, para placas de hasta 100 × 100 mm, con las cifras de cada uno) y más caro por encima: es el tamaño que encaja bien en sus paneles compartidos.

### Una placa hecha en casa

Una placa de una o dos caras también se puede hacer en casa: se transfiere el dibujo al cobre (con tóner, con película fotosensible o con una fresadora), se graba con un ácido y se taladra. Lo que no se puede hacer en casa con facilidad es el paso 3: **los agujeros no quedan metalizados**. Una placa casera de dos caras no tiene barriles, así que cada paso de una cara a la otra exige un hilo soldado por los dos lados, y una patilla de un componente solo conecta con la cara en la que está soldada. Lo verás en la avería de este capítulo. Con fabricantes de prototipos que cobran unos pocos euros por cinco placas, hacerlas en casa ya es más una afición que un ahorro.

## Del esquema al fabricante

Diseñar una placa es convertir un esquema en ficheros de fabricación, y en ese camino hay unas etapas que se repiten en cualquier programa de diseño. El libro usa **KiCad 10**, que es libre y gratuito y guarda todo en ficheros de texto que se pueden leer, comparar y generar desde Python (capítulo 3):

1. **El esquema** (`.kicad_sch`): los componentes como **símbolos** (un triángulo para el diodo, una caja con patillas numeradas para un chip) y sus conexiones. Dice *qué* va conectado con *qué*, nada más. Un buen esquema se lee como un texto y documenta el diseño (capítulo 4).
2. **Las huellas**: a cada símbolo se le asigna una **huella** (*footprint*), el dibujo de cobre, máscara, pasta y serigrafía donde se suelda el componente físico concreto. El mismo símbolo de una resistencia puede ir con una huella axial o con una 0603. Es el paso donde más placas se arruinan (capítulo 5).
3. **La comprobación del esquema** (ERC, *electrical rules check*): ¿hay patillas sin conectar, dos salidas unidas, una alimentación que nadie alimenta? (capítulos 3 y 4).
4. **La placa** (`.kicad_pcb`): el programa trae las huellas y la **lista de redes** (*netlist*), y el diseñador coloca los componentes, dibuja las pistas, las vías y los planos, y el contorno. Las líneas finas que unen pads de la misma red hasta que se enrutan (el *ratsnest*) son la lista de redes hecha visible. Aquí se decide casi todo lo que cuentan las partes II a IV.
5. **La comprobación de la placa** (DRC, *design rules check*): separaciones, anchos, anillos, pads sin conectar y diferencias con el esquema, contra las reglas del fabricante.
6. **La salida a fabricación**: un fichero **Gerber** por capa (cobre, máscara, serigrafía, pasta, contorno), un fichero de **taladros** (formato Excellon), y para el montaje, la lista de materiales (BOM) y las posiciones de los componentes (capítulo 21).

![Diagrama de bloques del flujo de diseño de una placa, en dos filas. Primera fila, de izquierda a derecha: el esquema, fichero .kicad_sch, con su ERC (capítulos 3 y 4); las huellas, una por símbolo (capítulo 5); y la placa, fichero .kicad_pcb, donde se colocan los componentes, se rutan las pistas y se dibujan los planos, con su DRC (capítulos 7 a 20). Una flecha discontinua vuelve de la placa al esquema, porque lo que falla en la placa se arregla a menudo en el esquema. De la placa baja una flecha a la segunda fila, que va de derecha a izquierda: la fabricación, con los Gerber, los taladros, la BOM y las posiciones (capítulo 21); el fabricante, que hace la placa desnuda y su prueba eléctrica (capítulo 21); y el montaje y la prueba: soldar, encender y medir (capítulos 23 y 24).](figures/01-design-flow.svg "Del esquema a la placa montada, con el capítulo del libro que trata cada etapa")

Así sale la parte de fabricación del diseño de ejemplo del libro, `led-demo` (un LED con su resistencia, que el capítulo 3 desmonta pieza a pieza), exportada con `kicad-cli`, la herramienta de línea de órdenes de KiCad, en su versión 10.0.9:

```text
$ kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o fab/ led-demo.kicad_pcb
$ kicad-cli pcb export drill -o fab/ led-demo.kicad_pcb
$ ls -1 fab
led-demo-B_Cu.gbl
led-demo-B_Mask.gbs
led-demo-B_Silkscreen.gbo
led-demo.drl
led-demo-Edge_Cuts.gm1
led-demo-F_Cu.gtl
led-demo-F_Mask.gts
led-demo-F_Silkscreen.gto
led-demo-job.gbrjob
```

Un fichero por capa, el de taladros (`.drl`) y un fichero de trabajo (`.gbrjob`) que describe el conjunto. Las extensiones (`.gtl`, *top layer*; `.gbs`, *bottom solder mask*…) son una costumbre heredada de un programa antiguo que casi todos los fabricantes reconocen. Y el principio del de cobre de la cara de arriba:

```text
%TF.GenerationSoftware,KiCad,Pcbnew,10.0.9*%
%TF.CreationDate,2026-12-26T14:33:03+01:00*%
%TF.ProjectId,led-demo,6c65642d-6465-46d6-9f2e-6b696361645f,rev?*%
%TF.SameCoordinates,Original*%
%TF.FileFunction,Copper,L1,Top*%
%TF.FilePolarity,Positive*%
%FSLAX46Y46*%
G04 Gerber Fmt 4.6, Leading zero omitted, Abs format (unit mm)*
G04 Created by KiCad (PCBNEW 10.0.9) date 2026-12-26 14:33:03*
%MOMM*%
%LPD*%
G01*
G04 APERTURE LIST*
%TA.AperFunction,ComponentPad*%
%ADD10R,1.800000X1.800000*%
%TD*%
%TA.AperFunction,ComponentPad*%
%ADD11C,1.800000*%
%TD*%
```

Es texto. Las líneas `%TF…*%` son **atributos** de la versión X2 del formato: dicen qué programa lo generó, cuándo y para qué proyecto y, lo importante, que este fichero es el cobre de la capa 1, la de arriba, de modo que el fabricante no tiene que adivinarlo por el nombre. Las que empiezan por `G04` son comentarios. `%MOMM*%` fija las unidades en milímetros; `%ADD10R,1.800000X1.800000*%` define la «apertura» 10, un rectángulo de 1,8 × 1,8 mm (la almohadilla cuadrada de la patilla 1 del LED, que marca su cátodo), y la 11, un círculo de 1,8 mm (la otra patilla del LED); el atributo `%TA.AperFunction,ComponentPad*%` que las precede dice que son almohadillas de componentes, no vías ni pistas. El resto del fichero son coordenadas con las que esas aperturas se «flashean» o se arrastran para dibujar las pistas. `%FSLAX46Y46*%` dice que las coordenadas tienen 4 cifras enteras y 6 decimales:

```python
entero, decimal = 4, 6
print(10 ** -decimal * 1e6, "nm")  # => 1.0 nm
```

Un nanómetro de resolución: el formato no limita nada. Lo que limita es el proceso del fabricante, que trabaja con tolerancias de centésimas de milímetro. El capítulo 21 recorre los Gerber y los taladros por dentro.

## El mapa del libro

Este libro sigue a *Circuitos*, *Electrónica digital y microcontroladores*, *Electrónica analógica* y *Electrónica de potencia*, y convierte sus circuitos en placas. Está en cinco partes, y cada una termina con un proyecto:

| Parte | Capítulos |
|---|---|
| I. Del esquema a la placa | 1 Qué es una placa de circuito impreso · 2 Leer una hoja de datos · 3 KiCad por dentro · 4 Un esquema bien hecho · 5 Huellas y encapsulados · 6 **Proyecto de mesa:** primera placa |
| II. El cobre como componente | 7 Pistas · 8 Capas, vías y apilado · 9 Masas y retornos · 10 Desacoplo y alimentación · 11 **Proyecto de mesa:** placa del buck de referencia |
| III. Señales rápidas | 12 Cuándo una pista es una línea de transmisión · 13 Impedancia controlada y reflexiones · 14 Diafonía y pares diferenciales · 15 El layout de un microcontrolador · 16 **Proyecto de mesa:** placa con ATmega328P |
| IV. Interferencias y entorno | 17 Emisiones · 18 Inmunidad y ESD · 19 La placa como disipador · 20 Analógico y digital juntos |
| V. Fabricar, montar y probar | 21 Del diseño al fabricante · 22 **Proyecto:** un DRC de juguete · 23 Montaje y soldadura SMD · 24 Probar la primera placa · 25 Diseñar para probar y reparar · 26 **Proyecto de mesa final:** la placa de la báscula |

- **La parte I** es el oficio básico: leer de verdad una hoja de datos (que es de donde sale casi todo dato de una placa), entender qué guarda KiCad en sus ficheros y qué comprueban el ERC y el DRC, dibujar esquemas que se entiendan y elegir y comprobar huellas. Termina con la primera placa: la fuente regulada del capítulo 6 de *Electrónica de potencia*, toda de agujero pasante y en dos capas.
- **La parte II** trata el cobre como lo que es, un componente con resistencia, inductancia y capacidad: el ancho de las pistas, las capas y las vías, por dónde vuelve la corriente y cómo se desacopla una alimentación. El proyecto es la placa del buck de referencia de *Electrónica de potencia*.
- **La parte III** explica cuándo una pista deja de ser un cable y se convierte en una línea de transmisión, con sus reflexiones y su diafonía, y lo aplica a la placa de un microcontrolador, que es el proyecto: un ATmega328P con USB.
- **La parte IV** mira la placa desde fuera: lo que emite, lo que le entra (las descargas electrostáticas), cómo se calienta y cómo conviven en ella una medida de microvoltios y un microcontrolador.
- **La parte V** cierra el ciclo: qué se manda al fabricante y qué revisar antes, un DRC propio en Python para entender qué comprueba, la soldadura SMD, el primer encendido de una placa recién montada y cómo diseñarla para poder probarla y repararla. El proyecto final es la placa de la báscula de *Electrónica analógica*.

Los diseños del libro (`books/pcb/designs/`) no se dibujan a mano: un programa en Python genera el esquema y la placa con KiCad, y un comprobador les pasa el ERC, el DRC y la exportación a Gerber cada vez que cambian. El capítulo 3 explica cómo. Fabricarlos es opcional: cada proyecto da las medidas esperadas, calculadas o simuladas, para que puedas montarlo en una placa encargada a un fabricante o seguirlo solo sobre el papel.

Como en los libros anteriores, ningún montaje usa la red de 230 V: fuentes de laboratorio de baja tensión, USB o pilas.

## En la mesa

Necesitas una placa virgen de fibra de vidrio de doble cara de 100 × 100 mm (de las que se venden para hacer placas en casa, de 1,6 mm y con cobre en las dos caras), un calibre, un multímetro con escala de capacidad (si tiene una de 2 nF o similar, mejor), una lupa de unos 10 aumentos y cualquier placa vieja de un aparato desmontado, sin alimentar.

1. **El grueso.** Mide con el calibre el grueso de la placa virgen en varios puntos. Lo esperado: 1,6 mm, con la tolerancia que publique el fabricante del material (si la conoces); la diferencia entre puntos te da una idea de su uniformidad.
2. **La capacidad entre caras.** Pon el multímetro en la escala de capacidad, toca con las dos puntas en el aire y apunta lo que marca (la capacidad de los cables): réstala de lo que midas, o usa el modo relativo si lo tiene. Toca después una cara con cada punta, con pinzas de cocodrilo para no mover nada. Lo esperado, con la cuenta de la sección de las capas: unos 260 pF.
3. **Una placa real, con lupa.** En la placa vieja, identifica: la máscara (¿de qué color?, ¿cubre las vías o las deja al aire?), la serigrafía (¿qué referencias hay, se ve la polaridad de los diodos y los electrolíticos?), el acabado de las almohadillas (¿brilla como el estaño o es dorado y plano?), los componentes de agujero pasante y los de montaje superficial y, en estos, el tamaño (compáralos con el calibre: ¿hay 0603?, ¿0402?).
4. **Continuidad a través de una vía.** Con el multímetro en continuidad, sigue una pista de la cara de arriba hasta una vía y la de abajo que sale de ella. Lo esperado: continuidad (unos pocos miliohmios, que el multímetro no ve: el capítulo 8 las mide a cuatro hilos).

| Medida | Lo esperado | Margen razonable |
|---|---|---|
| Grueso de la placa virgen | 1,6 mm | según el fabricante del material |
| Capacidad entre caras, 100 × 100 mm | 260 pF | de 240 a 290 pF: la `εr` de 4,2 a 4,8, el grueso, los bordes y la precisión del multímetro |
| Continuidad a través de una vía | sí, prácticamente 0 Ω | — |

El margen de la capacidad es ancho a propósito: el fabricante de la placa virgen no suele dar la `εr` de su material, el grueso tiene tolerancia, el campo que se escapa por los bordes añade un poco y la precisión de un multímetro en su escala de capacidad baja suele ser de algunos por ciento más unos cuantos picofaradios (míralo en su manual). Si te sale el doble o la mitad, sí hay algo raro: lo más probable es que el cobre de una de las caras no cubra la placa entera o que estés midiendo la capacidad de los cables.

<details class="ej" markdown="1">
<summary>Pista: ¿y si la placa virgen es de 0,8 mm?</summary>

La capacidad es inversamente proporcional a la distancia entre caras: con la mitad de grueso, el doble, unos 520 pF. Si tu medida no cuadra, revisa primero el grueso con el calibre. Este mismo razonamiento, al revés, es el que hace que las placas de cuatro capas, con su plano de masa a 0,2 mm de las pistas exteriores (capítulo 8), tengan lazos más pequeños y una capacidad entre planos útil.
</details>

## Avería

Has hecho en casa una placa de dos caras con un LED, su resistencia de 470 Ω y un conector de 5 V. La pista de +5 V va por la cara de arriba desde el conector hasta la almohadilla de la resistencia; de la otra almohadilla de la resistencia sale una pista por la cara de abajo hasta el LED, y del LED otra por abajo hasta la masa del conector. Has soldado todos los componentes por la cara de abajo, como en las placas de una cara. Al conectar los 5 V, el LED no enciende. Con el multímetro:

- Entre las dos patillas del conector: 5,0 V.
- Entre la patilla de la resistencia que da a la pista de +5 V, medida en la soldadura de la cara de abajo, y la masa: 0 V.
- Entre la pista de +5 V de la cara de arriba, justo al lado de la almohadilla, y la masa: 5,0 V.
- La resistencia, el LED y las pistas, medidos por separado, están bien.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La pista de +5 V llega hasta la almohadilla de la cara de arriba, pero la patilla de la resistencia solo está soldada a la almohadilla de la cara de abajo, y entre las dos caras no hay nada: **el agujero no está metalizado**. En una placa industrial, el barril de cobre del taladro une las dos almohadillas y la soldadura sube por dentro; en una placa hecha en casa, el agujero es solo un agujero en el FR-4. La medida de 5 V en la pista de arriba y 0 V en la soldadura de abajo, a dos milímetros de distancia, es la firma de ese corte.

Arreglos: soldar esa patilla también por la cara de arriba (con una resistencia axial, levantándola un poco de la placa para que llegue el soldador), o pasar un hilo por un taladro cercano y soldarlo por las dos caras (una vía hecha a mano). Para la próxima, al diseñar para hacerla en casa, se procura que las pistas de las dos caras se encuentren solo en vías de hilo y que las almohadillas de los componentes tengan su pista en la cara donde se sueldan. Encargada a un fabricante, la misma placa habría funcionado a la primera: el metalizado de los agujeros es justo lo que pagas.
</details>

## Resumen

- Una placa de dos caras es un sustrato de **FR-4** (vidrio y epoxi) con **cobre** en cada cara, una **máscara de soldadura** que cubre todo salvo las almohadillas, una **serigrafía** con referencias y polaridades, y un **acabado** (HASL, ENIG, OSP) en el cobre que queda al aire.
- La placa de dos capas de referencia del libro: 1,6 mm de FR-4, 35 µm de cobre en cada cara, 1,53 mm entre caras y `εr = 4,5`. Dos caras enfrentadas forman un condensador de unos 2,6 pF/cm².
- Los componentes de **agujero pasante** aguantan esfuerzos y se sueldan a mano con facilidad; los de **montaje superficial** ocupan varias veces menos y dejan libre la otra cara. Las placas reales mezclan los dos.
- La fabricación (taladrar, metalizar, grabar, máscara, acabado, serigrafía, contorno, prueba eléctrica) explica las reglas de diseño: taladro mínimo y relación de aspecto, ancho y separación mínimos, margen de la máscara, separación al borde. Las cifras son de cada fabricante.
- El flujo de diseño: esquema y ERC → huellas → placa (colocación, rutado, planos) y DRC → Gerber por capa, taladros, BOM y posiciones. Los Gerber son texto, con atributos X2 que dicen qué capa es cada fichero.
- Una placa casera de dos caras no tiene agujeros metalizados: cada paso de cara exige soldar por las dos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una placa de prototipos tiene el cobre de 35 µm en las dos caras y se fabrica con agujeros metalizados. Explica qué cambiaría, al diseñar y al montar, si se fabricara sin metalizar los agujeros.</summary>

Sin metalizado no hay barril de cobre que una las almohadillas de las dos caras, así que:

- **Las vías dejan de existir** como tales: cada cambio de cara necesita un hilo pasado por el taladro y soldado por los dos lados (o un remache).
- **Las patillas de los componentes** solo conectan con la cara en la que se sueldan. Un componente que tiene pistas en las dos caras hay que soldarlo por las dos, y eso no siempre es posible: un circuito integrado en DIP o un electrolítico apoyado en la placa tapan la cara de arriba. Al diseñar, se procura que las pistas de cada patilla vayan por la cara donde se va a soldar.
- **La unión mecánica** es peor: en un agujero metalizado la soldadura sube por dentro y agarra la patilla en toda su longitud; sin metalizar, solo agarra en la almohadilla de una cara, y un conector que se enchufa a menudo acaba arrancándola.

Por eso los agujeros metalizados son el estándar en cualquier placa de dos caras encargada a un fabricante: no es un lujo, es lo que hace que las dos caras sean un único circuito.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la capacidad entre una pista de 2 mm de ancho y 40 mm de largo de la cara de arriba y un plano de masa en la cara de abajo de la placa de dos capas de referencia, con la fórmula del condensador plano. ¿Por qué el valor real será algo mayor?</summary>

Con la función de la sección de las capas, el área es la de la pista:

```python
print(round(c_placa_pf(2, 40), 2), "pF")  # => 2.08 pF
```

Unos 2 pF. El valor real es mayor porque la fórmula del condensador plano supone que todo el campo va recto de una placa a la otra, y eso solo es buena aproximación cuando las placas son mucho más anchas que la distancia entre ellas. Aquí la pista mide 2 mm y está a 1,53 mm del plano: buena parte del campo sale por los bordes de la pista y se curva hasta el plano (el **campo de borde**, *fringing*), y además una parte va por el aire de encima, con `εr = 1`. Con una pista tan estrecha comparada con la distancia al plano, el campo de borde puede añadir una fracción importante. Los capítulos 13 y 14 calculan esta capacidad con fórmulas publicadas y con un resolvedor de campo, que sí tienen en cuenta los bordes.
</details>

<details class="ej" markdown="1">
<summary>3. Tienes que encargar 50 placas de 60 × 45 mm. Con el panel hipotético de la sección de fabricación (300 × 250 mm, 10 mm de borde, 2 mm entre placas), ¿cuántas caben por panel si las colocas a lo ancho y cuántas si las giras? ¿Cuántos paneles necesitas?</summary>

La función `placas_por_panel` calcula las dos orientaciones:

```python
print(placas_por_panel((300, 250), (60, 45)))  # => 16
print(placas_por_panel((300, 250), (45, 60)))  # => 18
```

Sin girar: en los 280 mm útiles a lo ancho caben 4 placas de 60 mm (con sus 2 mm de separación: 4·62 = 248) y en los 230 mm de alto, 4 de 45 mm; 16 placas. Giradas: 6 de 45 mm a lo ancho (6·47 = 282 mm, que entra porque la última separación no hace falta) y 3 de 60 a lo alto; 18 placas. Para 50 placas: 3 paneles en los dos casos (48 no llegan con 16 por panel; 54 sobran con 18), pero girándolas te sobran 4 placas de repuesto en lugar de quedarte a dos de las 50. En la práctica, el fabricante paneliza por su cuenta con sus propias medidas (o te pide que entregues un panel ya hecho, capítulo 21), y por eso conviene consultar su calculadora de precios con las dos orientaciones y con un par de milímetros menos de placa: a veces el precio salta por muy poco.
</details>
