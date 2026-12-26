# KiCad por dentro

Puedes usar KiCad durante años sin abrir uno de sus ficheros con un editor de texto. Pero el día que la placa no coincide con el esquema, que un compañero abre tu proyecto y le faltan las huellas, que el DRC sale limpio y el fabricante te devuelve la placa con un cortocircuito, o que quieres revisar qué ha cambiado entre dos versiones del diseño, lo que salva la tarde es saber qué guarda KiCad, dónde lo guarda y qué comprueba exactamente cada herramienta. KiCad lo pone fácil: todo son ficheros de texto con un formato sencillo y documentado, y casi todo lo que hace el programa se puede hacer también desde la línea de órdenes.

Este capítulo desmonta un proyecto de KiCad pieza a pieza con el diseño más pequeño del libro, `led-demo`: un LED con su resistencia y un conector. Verás qué hay en cada fichero, el formato de S-expressions en el que están escritos (y escribirás un lector en veinte líneas de Python), cómo se relacionan el esquema, las bibliotecas y la placa a través de la netlist, qué comprueban el ERC y el DRC y qué no, cómo se usa `kicad-cli` y cómo genera el libro sus diseños desde Python para que se puedan comprobar como los ejemplos de código. Todo lo que sale aquí es de **KiCad 10.0.9**; las salidas de `kicad-cli` son reales, de esa versión. Los criterios para dibujar un buen esquema son del capítulo 4 y las huellas, del 5.

## Un proyecto son varios ficheros

Un proyecto de KiCad es una carpeta. La del diseño de ejemplo, en `books/pcb/designs/led-demo/`, tiene estos ficheros:

```text
led-demo.kicad_pro
led-demo.kicad_sch
led-demo.kicad_pcb
sym-lib-table
fp-lib-table
build.py
```

- **`led-demo.kicad_pro`**, el proyecto. Es el único que no es una S-expression: es JSON. Guarda los ajustes que comparten el esquema y la placa: las **reglas de diseño** que comprueba el DRC (separación mínima, ancho mínimo de pista, taladro mínimo…), las **clases de red** con su ancho y su separación, la configuración del ERC y la lista de hojas. Abrir el proyecto es abrir este fichero.
- **`led-demo.kicad_sch`**, el esquema: símbolos, cables, etiquetas, uniones, textos y el cajetín. Un esquema jerárquico tiene un `.kicad_sch` por hoja (capítulo 4).
- **`led-demo.kicad_pcb`**, la placa: las capas y el apilado, las huellas colocadas, las pistas, las vías, las zonas de cobre (con su relleno ya calculado), el contorno y la serigrafía.
- **`sym-lib-table`** y **`fp-lib-table`**, las tablas de bibliotecas **del proyecto**: qué bibliotecas de símbolos y de huellas usa y dónde están. Además de estas, KiCad tiene unas tablas **globales**, en la configuración de cada usuario, que valen para todos los proyectos.
- **`build.py`** no es de KiCad: es la fuente desde la que el libro genera los otros cinco (lo verás al final del capítulo).

KiCad crea además un `led-demo.kicad_prl` con los ajustes locales de quien lo tiene abierto (capas visibles, zoom), que no se comparte ni se versiona, y, si están activadas, copias de seguridad. Lo que importa para reproducir un diseño son los cinco primeros.

![Diagrama de los ficheros de un proyecto de KiCad. Arriba, las bibliotecas de la instalación: los símbolos, en ficheros como Device.kicad_sym, y las huellas, en carpetas como LED_THT.pretty con un fichero .kicad_mod por huella. Debajo de cada una, su tabla: sym-lib-table y fp-lib-table, que apuntan a las bibliotecas con variables como ${KICAD10_FOOTPRINT_DIR}. Las flechas siguen hacia la carpeta del proyecto: la de los símbolos llega al .kicad_sch, que guarda los símbolos copiados, los cables y las etiquetas y pasa el ERC; la de las huellas llega al .kicad_pcb, que guarda las huellas copiadas, las pistas y las zonas ya rellenas y pasa el DRC. Del .kicad_sch sale una flecha rotulada netlist hacia el .kicad_pcb. Al lado, el .kicad_pro, en JSON, con las reglas del DRC, las clases de red y los ajustes, apunta con una flecha discontinua al .kicad_pcb. Del .kicad_pcb baja una flecha, rotulada kicad-cli pcb export, a la fabricación: Gerber, taladros y BOM.](figures/03-project-files.svg "Los ficheros de un proyecto: las bibliotecas llegan al esquema y a la placa a través de sus tablas, y la netlist une los dos")

## El formato: S-expressions

El esquema, la placa, las bibliotecas y las tablas están escritos en **S-expressions**, la notación de listas entre paréntesis que viene de Lisp. Según la documentación del formato de KiCad, cada elemento es un *token* en minúsculas seguido de sus atributos, todo entre paréntesis; los atributos pueden ser números, cadenas entre comillas u otras listas. Este es el principio de la placa del diseño de ejemplo:

```text
(kicad_pcb
	(version 20260206)
	(generator "pcbnew")
	(generator_version "10.0")
	(general
```

La `version` tiene forma de fecha y dice con qué versión del formato está escrito el fichero: un KiCad más antiguo no abre un fichero de una versión posterior, y uno más moderno lo lee y lo guarda en la suya (`kicad-cli pcb upgrade` y `sch upgrade` hacen esa conversión sin abrir el editor). `generator` dice quién lo escribió: `pcbnew`, el editor de placas.

Tres convenios valen para todo el formato, y conviene tenerlos claros antes de leer coordenadas:

- **Las longitudes van en milímetros**, con decimales, aunque en el editor trabajes en milésimas de pulgada. La documentación del formato lo dice para todos los valores, y añade que la resolución interna de la placa es de un nanómetro.
- **La Y crece hacia abajo**, como en la pantalla: un punto con más Y está más abajo en la hoja o en la placa.
- **Los ángulos van en grados**, en sentido antihorario tal como se ve en la pantalla.

Cada elemento lleva además un **UUID**, un identificador único que KiCad usa para seguir al elemento aunque cambie todo lo demás: el símbolo R1 del esquema y la huella R1 de la placa están unidos por el UUID del símbolo, no por la referencia «R1», y por eso renombrar un componente no rompe esa unión. La documentación dice que son UUID de versión 4, aleatorios.

### Un símbolo en el esquema

En el `.kicad_sch`, la resistencia R1 colocada es un nodo `symbol` (lo recorto: cada propiedad lleva también su fuente y su posición):

```text
	(symbol
		(lib_id "Device:R")
		(at 50.8 45.72 0)
		(unit 1)
		(in_bom yes)
		(on_board yes)
		(uuid "a289b25f-5762-5110-ab82-ed4860a63f48")
		(property "Reference" "R1"
		(property "Value" "470"
		(property "Footprint" "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
		(pin "1"
			(uuid "bcb22da9-b4d8-5369-8f26-959532888791")
		)
		(pin "2"
			(uuid "8917f492-27a8-5ff3-a0f1-1c5448d15f84")
		)
```

`lib_id` dice de qué biblioteca y qué símbolo es (`Device:R`: el símbolo `R` de la biblioteca `Device`), `at` dónde está y con qué giro, y las propiedades llevan la referencia, el valor y la **huella**: el nombre de la huella de la placa, en la misma forma `biblioteca:huella`. El esquema no guarda el dibujo de la resistencia en cada símbolo colocado: lo guarda una vez, al principio del fichero, en la sección `lib_symbols`. El manual de KiCad lo explica así: al añadir un símbolo al esquema, KiCad incrusta en él una copia del símbolo de la biblioteca, para que el esquema no dependa de las bibliotecas del sistema. Por eso un esquema se abre bien en un ordenador que no tiene tus bibliotecas, y por eso el ERC puede avisar de que la copia de un símbolo ya no coincide con la de la biblioteca (alguien la actualizó).

Los cables son aún más simples: dos puntos.

```text
	(wire
		(pts
			(xy 50.8 39.37) (xy 50.8 41.91)
		)
```

Y aquí está la regla de conectividad que más sorprende al principio: en el esquema, dos cosas están conectadas **si un extremo de una toca un extremo o un pin de la otra**. Un cable que pasa por encima del extremo de un pin sin terminar en él no lo conecta, y dos cables que se cruzan tampoco se unen, salvo que haya un punto de unión. El esquema no guarda las redes: las calcula cada vez a partir de estas coincidencias de coordenadas.

### Una huella en la placa

En el `.kicad_pcb`, en cambio, las redes sí están escritas en cada pad. Este es el LED D1 de la placa, recortado a lo que importa:

```text
	(footprint "LED_THT:LED_D5.0mm"
		(layer "F.Cu")
		(at 124 108.73 180)
		(pad "1" thru_hole rect
			(at 0 0 180)
			(size 1.8 1.8)
			(drill 0.9)
			(layers "*.Cu" "*.Mask")
			(net "GND")
		)
		(pad "2" thru_hole circle
			(at 2.54 0 180)
			(size 1.8 1.8)
			(drill 0.9)
			(layers "*.Cu" "*.Mask")
			(net "/LED_A")
		)
```

La huella está en la cara superior (`F.Cu`), en (124, 108,73) mm, girada 180°. Cada pad tiene su forma (un rectángulo para el 1, que marca el cátodo; un círculo para el 2), su tamaño, su taladro, las capas en las que existe (`*.Cu`, todas las de cobre, porque es pasante; `*.Mask`, una abertura en la máscara de las dos caras) y su **red**. La red `/LED_A` lleva una barra porque es una etiqueta local de la hoja raíz del esquema; `GND` viene de un símbolo de alimentación, que es global, y no la lleva.

Fíjate en las coordenadas de los pads: `(at 2.54 0 180)` no es la posición del pad en la placa, sino **en la huella**, en su propio sistema de coordenadas, antes de girarla. Para saber dónde cae el pad 2 en la placa hay que girar el punto (2,54, 0) con la huella y sumarle la posición de esta. Lo hacemos en Python enseguida.

![Dos vistas del LED D1. Arriba, en la huella LED_D5.0mm.kicad_mod, con los ejes x hacia la derecha e y hacia abajo y el origen (0, 0) en el centro del pad 1, que es cuadrado; el pad 2, redondo, está a su derecha, en (2,54, 0); al lado, los textos pad 1: (at 0 0) y pad 2: (at 2.54 0). Abajo, la misma huella en la placa led-demo.kicad_pcb, colocada con (at 124 108.73 180): el pad 1 está en el origen de la huella, (124, 108,73), y el pad 2 queda a su izquierda, en (121,46, 108,73); una flecha curva indica el giro de 180°, con la nota de que (2,54, 0) pasa a (−2,54, 0).](figures/03-pad-coordinates.svg "La posición de un pad se guarda en el sistema de la huella: en la placa hay que girarla y desplazarla")

## Un lector de S-expressions en veinte líneas

El formato es tan regular que un lector cabe en una función: se parte el texto en paréntesis, cadenas entre comillas y palabras, y se van apilando listas. Así se lee la huella de arriba (la he copiado del fichero tal cual, quitando las propiedades y los dibujos):

```python
import math
import re

TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')

def parse(text):
    """Convierte una S-expression en listas anidadas de cadenas."""
    pila = [[]]
    for tok in TOKEN.findall(text):
        if tok == "(":
            pila.append([])
        elif tok == ")":
            hecho = pila.pop()
            pila[-1].append(hecho)
        else:
            pila[-1].append(tok.strip('"'))
    return pila[0][0]

def hijos(nodo, nombre):
    return [h for h in nodo[1:] if isinstance(h, list) and h[0] == nombre]

d1 = parse('''
(footprint "LED_THT:LED_D5.0mm"
  (layer "F.Cu")
  (at 124 108.73 180)
  (pad "1" thru_hole rect (at 0 0 180) (size 1.8 1.8) (drill 0.9)
    (layers "*.Cu" "*.Mask") (net "GND"))
  (pad "2" thru_hole circle (at 2.54 0 180) (size 1.8 1.8) (drill 0.9)
    (layers "*.Cu" "*.Mask") (net "/LED_A")))
''')
print(d1[0], d1[1])  # => footprint LED_THT:LED_D5.0mm
print(len(hijos(d1, "pad")), "pads")  # => 2 pads
```

El lector no sabe nada de KiCad: devuelve listas cuyo primer elemento es el nombre del nodo. Con él, colocar un pad en la placa es una rotación y una suma. Como la Y crece hacia abajo y los ángulos van en sentido antihorario en la pantalla, la rotación lleva los signos del seno al revés que en el plano de las matemáticas:

```python
def en_placa(huella, pad):
    """Coordenadas del pad en la placa: gira con la huella y se suma su posición."""
    x0, y0, *giro = map(float, hijos(huella, "at")[0][1:])
    px, py = map(float, hijos(pad, "at")[0][1:3])
    a = math.radians(giro[0] if giro else 0.0)
    # Y hacia abajo y ángulos en sentido antihorario en la pantalla.
    x = x0 + px * math.cos(a) + py * math.sin(a)
    y = y0 - px * math.sin(a) + py * math.cos(a)
    return round(x, 4), round(y, 4)

pad1, pad2 = hijos(d1, "pad")
print(en_placa(d1, pad1))  # => (124.0, 108.73)
print(en_placa(d1, pad2))  # => (121.46, 108.73)
```

El pad 2 cae en (121,46, 108,73). Y la pista que une la resistencia con el LED, en el mismo fichero, termina exactamente ahí:

```text
	(segment
		(start 116.62 108.73)
		(end 121.46 108.73)
		(width 0.5)
		(layer "F.Cu")
		(net "/LED_A")
```

Una pista es un segmento recto con su ancho, su capa y su red; una pista con codos son varios segmentos que comparten extremos. KiCad no guarda que esa pista «va al pad 2 de D1»: guarda dos coordenadas, y la conectividad sale, como en el esquema, de que el extremo cae dentro del pad. Lo verás romperse en la práctica de este capítulo.

Con veinte líneas de Python has leído una placa de KiCad. No es una curiosidad: es lo que hace la herramienta del libro para dibujar las figuras de las placas sin tener KiCad instalado, y lo que permite revisar un diseño con un `diff`, generar uno desde un programa o escribir comprobaciones propias que KiCad no trae.

## Las bibliotecas y sus tablas

Los símbolos viven en **bibliotecas de símbolos**, un fichero `.kicad_sym` por biblioteca (`Device.kicad_sym`, `Regulator_Linear.kicad_sym`…), y las huellas en **bibliotecas de huellas**, una carpeta `.pretty` por biblioteca con un `.kicad_mod` por huella (`LED_THT.pretty/LED_D5.0mm.kicad_mod`). Las dos son S-expressions, y las oficiales vienen con KiCad (en Linux, bajo `/usr/share/kicad`).

El nombre `LED_THT:LED_D5.0mm` tiene dos partes: el **apodo** de la biblioteca y el nombre de la huella. El apodo no es una ruta: es una entrada de una tabla. Esta es la `fp-lib-table` del diseño de ejemplo, que generó el libro y que KiCad lee igual que las suyas:

```text
(fp_lib_table
	(version 7)
	(lib
		(name "Connector_PinHeader_2.54mm")
		(type "KiCad")
		(uri "${KICAD10_FOOTPRINT_DIR}/Connector_PinHeader_2.54mm.pretty")
		(options "")
		(descr "")
	)
	(lib
		(name "LED_THT")
		(type "KiCad")
		(uri "${KICAD10_FOOTPRINT_DIR}/LED_THT.pretty")
		(options "")
		(descr "")
	)
```

La ruta no es absoluta: empieza por una **variable de entorno de KiCad**, `${KICAD10_FOOTPRINT_DIR}`, que cada instalación define apuntando a sus bibliotecas oficiales. Así el proyecto se abre igual en Linux, en Windows o en macOS. La tabla de símbolos usa `${KICAD10_SYMBOL_DIR}` del mismo modo.

Este diseño de las tablas tiene una consecuencia práctica. Si creas tu propia biblioteca de huellas en `/home/ana/kicad/mis-huellas.pretty` y la añades a tu tabla **global**, tus proyectos funcionan en tu ordenador y en ningún otro: la tabla global no viaja con el proyecto. Lo portátil es poner la biblioteca dentro de la carpeta del proyecto y declararla en la tabla **del proyecto** con la variable `${KIPRJMOD}`, que KiCad define como la carpeta del proyecto abierto. Lo mismo vale para los símbolos, con un matiz que ya conoces: el esquema lleva su copia de cada símbolo, así que se seguirá abriendo, pero la placa no podrá traer una huella cuya biblioteca no encuentra.

## Del esquema a la placa: la netlist

El esquema y la placa son dos ficheros independientes, y lo que los une es la **netlist**: la lista de componentes, con su huella, y de redes, con los pines que toca cada una. En el editor de placas, la orden *Update PCB from Schematic* del menú *Tools* (cito la interfaz en inglés, que es la del manual; tecla `F8`) calcula la netlist del esquema y la aplica a la placa: añade las huellas nuevas, quita las que sobran, cambia las que tienen otra huella o valor y asigna a cada pad su red. Desde la línea de órdenes se puede exportar para verla:

```text
$ kicad-cli sch export netlist -o led-demo.net led-demo.kicad_sch
```

El resultado es otra S-expression. Su parte de redes, para las dos que tocan la resistencia y el LED (recortada), dice esto:

```text
		(net
			(code "2")
			(name "/LED_A")
			(class "Default")
			(node
				(ref "D1")
				(pin "2")
				(pinfunction "A_2")
				(pintype "passive")
			)
			(node
				(ref "R1")
				(pin "2")
				(pintype "passive")
			)
		)
		(net
			(code "3")
			(name "GND")
```

Cada red lleva sus nodos (referencia y número de pin), el tipo eléctrico de cada pin, que es lo que usa el ERC, y la **clase de red** (`Default`), que es lo que usa la placa para saber qué ancho y qué separación le tocan a sus pistas. El número de pin es la clave de todo: la placa no sabe que el pin 2 del LED es el ánodo; sabe que el pad «2» de la huella `LED_D5.0mm` va a la red `/LED_A`. Si el símbolo numera sus pines de una manera y la huella de otra, la netlist conecta lo que no es, y ninguna comprobación automática lo ve (es el tema de los capítulos 4 y 5).

## El ERC: lo que se puede comprobar en el esquema

El **ERC** (*Electrical Rules Check*) se lanza en el editor de esquemas desde *Inspect → Electrical Rules Checker* o con `kicad-cli sch erc`. Trabaja sobre la netlist recién calculada y busca lo que no tiene sentido eléctrico: pines sin conectar que no llevan la marca de «sin conexión», cables y etiquetas con un extremo suelto, dos salidas unidas, una entrada de alimentación que nadie alimenta. Para lo último usa el **tipo eléctrico** de cada pin, que viene del símbolo: en las bibliotecas de KiCad 10 hay pines `input`, `output`, `bidirectional`, `tri_state`, `passive`, `power_in`, `power_out`, `open_collector`, `open_emitter`, `unspecified`, `free` y `no_connect`, y una tabla configurable, el mapa de conflictos (*Pin Conflicts Map*), dice qué combinación de tipos es correcta, cuál es aviso y cuál error. El capítulo 4 lo desmonta con un esquema lleno de errores; aquí basta con el informe del diseño de ejemplo:

```text
$ kicad-cli sch erc -o erc.rpt led-demo.kicad_sch
Found 0 violations
Saved ERC Report to erc.rpt
$ cat erc.rpt
ERC report (2026-12-26T14:52:58, Encoding UTF8)
Report includes: Errors, Warnings

***** Sheet /

 ** ERC messages: 0  Errors 0  Warnings 0

 ** Ignored checks:
    - Global label only appears once in the schematic
    - Four connection points are joined together
    - SPICE model issue
    - Assigned footprint doesn't match footprint filters
```

El límite del ERC es el del propio esquema: comprueba que las conexiones son coherentes con los tipos de los pines, no que los valores, las huellas o el circuito sean correctos. La última comprobación ignorada lo ilustra: KiCad podría avisar de que la huella asignada a un símbolo no encaja con sus **filtros de huellas** (patrones como `R_*` que trae cada símbolo), pero viene desactivada.

## El DRC: lo que se puede comprobar en la placa

El **DRC** (*Design Rules Check*) se lanza en el editor de placas desde *Inspect → Design Rules Checker* o con `kicad-cli pcb drc`, y compara la geometría de la placa con las reglas del proyecto: las de la sección *Constraints* de la configuración de la placa (*Board Setup*), como la separación mínima entre cobre de redes distintas, el ancho mínimo de pista, el anillo mínimo o la distancia al borde, y las de las clases de red. Comprueba además que no haya dos redes tocándose (un cortocircuito), que los patios de las huellas (*courtyards*, capítulo 5) no se pisen, que la serigrafía no caiga sobre los pads, y la **conectividad**: que cada par de pads de una misma red esté unido por cobre. Con la opción de paridad, compara también la placa con el esquema.

Las reglas del diseño de ejemplo, tal como las guarda su `.kicad_pro` (un trozo del JSON):

```text
"min_clearance": 0.25,
"min_copper_edge_clearance": 0.5,
"min_hole_clearance": 0.25,
"min_through_hole_diameter": 0.3,
"min_track_width": 0.25,
"min_via_annular_width": 0.15,
```

Separaciones y anchos de 0,25 mm, taladro mínimo de 0,3 mm y medio milímetro de cobre al borde; la herramienta del libro pone además vías de 0,8 mm con taladro de 0,4 mm y pistas de 0,5 mm por defecto. Son valores prudentes para un fabricante de prototipos barato (cada uno publica los suyos, capítulo 21). Las opciones de `kicad-cli pcb drc`, según su propia ayuda:

```text
$ kicad-cli pcb drc --help
Usage: pcb drc [--help] [--output OUTPUT_FILE] [--define-var KEY=VALUE]... [--format FORMAT] [--all-track-errors] [--schematic-parity] [--units UNITS] [--severity-all] [--severity-error] [--severity-warning] [--severity-exclusions] [--exit-code-violations] [--refill-zones] [--save-board] INPUT_FILE
```

Dos de ellas merecen explicación. `--schematic-parity` es la comparación con el esquema (en el editor, la casilla *Test for parity between PCB and schematic*): busca huellas que faltan o sobran, valores y huellas distintos y redes que no coinciden. `--refill-zones` rellena las zonas antes de comprobar, y aquí hay una sutileza: **el relleno de una zona se guarda en el fichero**, ya calculado (los nodos `filled_polygon` del `.kicad_pcb`), y si mueves algo y no vuelves a rellenar, el relleno guardado se queda como estaba, pisando lo que hayas movido. El manual de KiCad avisa de que sin rellenar antes el DRC puede dar resultados incorrectos. Este es el informe de la placa de ejemplo, con las dos opciones:

```text
$ kicad-cli pcb drc --schematic-parity --refill-zones -o drc.rpt led-demo.kicad_pcb
Found 0 violations
Found 0 unconnected items
Found 0 schematic parity issues
$ cat drc.rpt
** Drc report for led-demo.kicad_pcb **
** Report includes: Errors, Warnings **

** Found 0 DRC violations **

** Found 0 unconnected pads **

** Found 0 Footprint errors **

** Ignored checks **
    - Footprint has no courtyard defined
    - Track endpoint not centered on via
    - Tuning profile track geometries
    - Footprint doesn't match symbol's footprint filters
    - Footprint component type doesn't match footprint pads

** End of Report **
```

Tres listas: infracciones de las reglas, pads sin conectar y errores de huella (que es donde salen las diferencias con el esquema). Para ver la paridad en acción, cambio en el esquema el valor de R1 de 470 a 330 Ω sin actualizar la placa:

```text
** Found 1 Footprint errors **
[footprint_symbol_mismatch]: Value (R1) doesn't match symbol value (470)
    Local override; warning
    @(109.0000 mm, 108.7300 mm): Footprint R1
```

El mensaje nombra la huella R1 y el valor que tiene en la placa, 470, que ya no es el del símbolo. El DRC sin `--schematic-parity` habría salido limpio: la placa es coherente consigo misma; lo que no es, es la placa que corresponde a ese esquema.

Como el ERC, el DRC tiene sus límites, y es importante tenerlos presentes porque un «0 violations» da mucha confianza. Comprueba geometría contra reglas; no sabe si la pista de 0,25 mm lleva 3 A (capítulo 7), si el condensador de desacoplo está a 3 cm del chip (capítulo 10), si la señal rápida cruza una ranura del plano (capítulo 9) o si la huella del regulador tiene las patillas en el orden del regulador que vas a montar (capítulo 5). Las reglas las pones tú: un DRC limpio con reglas que no son las de tu fabricante no vale nada.

## kicad-cli: KiCad sin ventanas

Todo lo anterior se ha hecho sin abrir el programa. `kicad-cli` es la herramienta de línea de órdenes que viene con KiCad, y su ayuda resume lo que sabe hacer:

```text
$ kicad-cli --help
Usage: kicad-cli [--version] [--help] {fp,jobset,pcb,sch,sym,version}

Subcommands:
  fp            Footprint and Footprint Libraries
  jobset        Jobset
  pcb           PCB
  sch           Schematics
  sym           Symbol and Symbol Libraries
  version       Reports the version info in various formats
$ kicad-cli pcb --help
Subcommands:
  drc        Runs the Design Rules Check (DRC) on the PCB and creates a report
  export     Export utilities (Gerbers, drill, position files, etc)
  import     Import a non-KiCad PCB file to KiCad format
  render     Renders the PCB in 3D view to PNG or JPEG image
  upgrade    Upgrade the board file's format to the latest one
```

Con `sch erc`, `pcb drc`, `sch export netlist` y `pcb export gerbers` y `drill` (los ficheros de fabricación, que salieron en el capítulo 1 y se desmontan en el 21), una placa se puede comprobar y fabricar desde un guion, en el ordenador de cualquiera o en un servidor de integración continua. Las opciones `--exit-code-violations` del ERC y del DRC hacen que la orden termine con error si hay infracciones, que es lo que necesita un guion para pararse. Y como los ficheros son texto, el control de versiones funciona: un `git diff` de un `.kicad_pcb` muestra qué huella se movió y qué pista cambió de ancho, con sus coordenadas.

## La herramienta del libro: diseños generados desde Python

En este libro los diseños no se dibujan con el ratón: se **generan** desde Python, como las figuras, para poder comprobarlos igual que los ejemplos de código. Cada diseño es una carpeta `books/pcb/designs/<id>/` con un `build.py` que escribe el esquema y la placa usando una pequeña biblioteca propia, `tools/kicad`. Este es el del diseño de ejemplo, entero salvo los comentarios:

```py
def schematic(out: Path) -> None:
    sch = Schematic(NAME, title="LED de demostración")
    r1 = sch.symbol("Device:R", "R1", "470", (40 * G, 36 * G), footprint=RESISTOR)
    d1 = sch.symbol("Device:LED", "D1", "rojo", (40 * G, 45 * G), rotation=90, footprint=LED)
    j1 = sch.symbol("Connector_Generic:Conn_01x02", "J1", "5 V", (60 * G, 42 * G),
                    footprint=HEADER)
    sch.wire(sch.power("power:+5V", (40 * G, 30 * G)), r1.pin("1"))
    sch.wire(r1.pin("2"), d1.pin("A"))
    sch.label("LED_A", r1.pin("2"))
    sch.wire(d1.pin("K"), sch.power("power:GND", (40 * G, 50 * G)))
    flag_5v, flag_gnd = (53 * G, 42 * G), (53 * G, 44 * G)
    sch.wire(j1.pin("1"), flag_5v, (50 * G, 42 * G), sch.power("power:+5V", (50 * G, 37 * G)))
    sch.wire(j1.pin("2"), flag_gnd, (50 * G, 44 * G), sch.power("power:GND", (50 * G, 50 * G)))
    sch.power("power:PWR_FLAG", flag_5v)
    sch.power("power:PWR_FLAG", flag_gnd, rotation=180)
    sch.write(out)


def board(out: Path) -> None:
    pcb = Board(out, NAME)
    pcb.outline_rect(100, 100, 30, 20)
    pcb.place("J1", (104, 108.73))
    pcb.place("R1", (109, 108.73))
    pcb.place("D1", (124, 108.73), rotation=180)
    pcb.connect(("J1", "1"), ("R1", "1"))
    pcb.connect(("R1", "2"), ("D1", "2"))
    pcb.zone("GND", "B.Cu")
    pcb.text("LED demo", (115, 116))
    pcb.save()
```

La parte del esquema **escribe el `.kicad_sch` directamente**, como texto: copia cada símbolo de la biblioteca oficial a `lib_symbols`, calcula dónde cae el extremo de cada pin (para que `r1.pin("2")` dé una coordenada a la que llevar un cable) y escribe los cables, las etiquetas y los símbolos de alimentación. Las posiciones van en múltiplos de `G = 1,27` mm, la rejilla del esquema, porque, como viste, un cable solo conecta si su extremo cae exactamente en el del pin. La parte de la placa usa en cambio el módulo `pcbnew` de KiCad, la biblioteca de Python que trae el propio editor: `Board` exporta la netlist del esquema recién escrito con `kicad-cli`, `place` pone cada huella con sus redes ya asignadas (nada se repite: la huella y las redes salen del esquema), `connect` traza una pista entre dos pads y se niega si no son de la misma red, `zone` crea un plano y `save` rellena las zonas y guarda.

Hay un requisito que un diseño hecho a mano no tiene: generar dos veces tiene que dar **los mismos bytes**, o no habría forma de comprobar que lo versionado está al día. Por eso la herramienta no usa UUID aleatorios: los del esquema los calcula con un hash (UUID de versión 5) a partir del nombre del proyecto y de lo que identifica cada elemento, y en la placa siembra el generador de UUID de KiCad con el nombre del proyecto antes de crear nada. Tampoco escribe fechas en el esquema.

Lo comprueba `tools/check_designs_kicad.py`, que hace con cada diseño, en un directorio temporal, lo mismo que harías tú antes de mandar una placa a fabricar: lo genera, le pasa el ERC (ningún error ni aviso), el DRC con paridad (ninguna infracción, ningún pad sin conectar, ninguna diferencia con el esquema), exporta los Gerber y los taladros, y compara lo generado con lo versionado byte a byte:

```text
$ python3.14 tools/check_designs_kicad.py --check books/pcb/designs/led-demo
== led-demo: OK
```

Necesita un Python que tenga `pcbnew` (en Linux, el del sistema; el capítulo 6 tiene los detalles). El resultado son ficheros de KiCad normales: abre `led-demo.kicad_pro` en KiCad 10 y tendrás el esquema y la placa para tocarlos con el ratón. Las figuras de las placas del libro se dibujan leyendo esos `.kicad_pcb` con un lector de S-expressions como el de antes, sin KiCad; esta es la del diseño de ejemplo:

![Vista de la placa led-demo, de 30 por 20 mm, desde la cara superior. A la izquierda, el conector J1 de dos pines; en el centro, la resistencia R1, horizontal, con sus dos pads separados 7,62 mm; a la derecha, el LED D1 con su pad cuadrado (el cátodo) a la derecha y el redondo (el ánodo) a la izquierda. Una pista en la cara superior une el pin 1 de J1 con el pad 1 de R1, y otra une el pad 2 de R1 con el ánodo de D1. La cara inferior es un plano de masa que ocupa toda la placa, al que se unen el pin 2 de J1 y el cátodo de D1. En la serigrafía, el texto LED demo.](figures/03-led-demo-board.svg "La placa del diseño de ejemplo, dibujada a partir de su .kicad_pcb")

## En la mesa

Esta práctica se hace en el ordenador, con KiCad 10 instalado (incluye `kicad-cli`) y un editor de texto. Vas a romper la placa de ejemplo a mano, predecir lo que dirá el DRC y comprobarlo.

**1. Abre el diseño.** Copia la carpeta `led-demo` a un directorio de trabajo, abre `led-demo.kicad_pro` en KiCad, mira el esquema y la placa, y cierra KiCad sin guardar. Pasa el DRC desde la línea de órdenes, como arriba: tiene que dar cero infracciones.

**2. Mueve el LED con el editor de texto.** En `led-demo.kicad_pcb`, busca la línea `(at 124 108.73 180)` de la huella `LED_THT:LED_D5.0mm` y cámbiala por `(at 121 108.73 180)`: el LED se desplaza 3 mm a la izquierda, pero las pistas, que son coordenadas sueltas, se quedan donde estaban. Antes de pasar el DRC, haz las cuentas:

```python
pad1_x = 121.0                 # el pad 1 (GND) está en el origen de la huella
pad2_x = 121.0 - 2.54          # el pad 2 (LED_A), girado 180°
lado = 1.8                     # pad de 1,8 mm
fin_pista, ancho = 121.46, 0.5  # extremo de la pista de LED_A, que no se ha movido
borde_izq_pad1 = pad1_x - lado / 2
print(round(borde_izq_pad1, 2), "<", round(fin_pista + ancho / 2, 2))  # => 120.1 < 121.71
print(round(pad2_x, 2), "mm: el pad 2 cae ahora sobre la pista")  # => 118.46 mm: el pad 2 cae ahora sobre la pista
```

El extremo de la pista de `LED_A` queda dentro del pad 1, que es de masa: un **cortocircuito**. El pad 2, que también es de `LED_A`, cae a mitad de esa misma pista (eso no es un error, es la misma red). Y el patio del LED se mete en el de la resistencia. Espera, como mínimo, un `shorting_items` entre `/LED_A` y `GND` y un `courtyards_overlap`.

**3. Pasa el DRC sin rellenar las zonas.** Con `kicad-cli pcb drc --schematic-parity -o drc.rpt led-demo.kicad_pcb`, KiCad 10.0.9 encuentra 10 infracciones. Las cabeceras, en orden:

```text
[solder_mask_bridge]: Rear solder mask aperture bridges items with different nets
[solder_mask_bridge]: Front solder mask aperture bridges items with different nets
[courtyards_overlap]: Courtyards overlap
[pth_inside_courtyard]: PTH inside courtyard
[shorting_items]: Items shorting two nets (nets /LED_A and GND)
[clearance]: Clearance violation ( clearance 0,2500 mm; actual 0,0000 mm)
[hole_clearance]: Hole clearance violation (board setup constraints hole clearance 0,2500 mm; actual 0,0000 mm)
[silk_over_copper]: Silkscreen clipped by solder mask
[silk_over_copper]: Silkscreen clipped by solder mask
[silk_over_copper]: Silkscreen clipped by solder mask
```

Están el cortocircuito y los patios, como esperabas, y algo más: tres infracciones (la de máscara de la cara de abajo, la de separación y la de separación del taladro) son del pad 2 del LED contra la **zona de masa de la cara inferior**, que sigue rellena como cuando el pad estaba en otro sitio. El relleno guardado pisa el pad.

**4. Rellena y vuelve a pasar.** Con `--refill-zones` añadido, salen 7: desaparecen exactamente esas tres, porque la zona se recalcula alrededor del pad en su nueva posición. El cortocircuito, los patios y la serigrafía siguen ahí, porque son de verdad.

**5. Deshazlo desde el esquema.** Vuelve a la versión buena del fichero, cambia en el `.kicad_sch` el valor de R1 (la propiedad `"Value" "470"` del símbolo colocado, no la de `lib_symbols`) y pasa el DRC con y sin `--schematic-parity`. Sin la opción, cero infracciones; con ella, el `footprint_symbol_mismatch` de la sección del DRC.

Si alguna cuenta no te cuadra, abre la placa en KiCad después de cada paso: verás el LED montado sobre la pista y las marcas del DRC en cada infracción.

## Avería

Ana diseña en su portátil una placa con un sensor y un regulador en SOT-223. Como la huella oficial no le convencía, se hizo una a su gusto en su propia biblioteca, `ana-huellas`, que añadió a la tabla global de KiCad, con la ruta `/home/ana/kicad/ana-huellas.pretty`. El ERC y el DRC salen limpios. Le pasa la carpeta del proyecto a Luis para que lo revise. Luis abre el esquema y lo ve perfecto. Abre la placa y también la ve perfecta. Pero cuando cambia el valor de una resistencia en el esquema y actualiza la placa desde el esquema (*Update PCB from Schematic*), el diálogo da un error: no encuentra la huella del regulador. ¿Qué ha pasado, y por qué el esquema y la placa se veían bien?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Las dos cosas que se veían bien se ven bien porque **llevan copias**: el esquema lleva en `lib_symbols` una copia de cada símbolo, y la placa lleva dentro cada huella entera, con todos sus pads y dibujos. Para abrirlos no hace falta ninguna biblioteca.

Lo que necesita la biblioteca es **actualizar la placa desde el esquema**: KiCad lee el campo `Footprint` de cada símbolo, `ana-huellas:SOT-223-ana`, busca el apodo `ana-huellas` en las tablas (la del proyecto y la global de quien tiene abierto el proyecto) y carga la huella de esa biblioteca. En el ordenador de Luis, `ana-huellas` no está en ninguna tabla: estaba en la **global de Ana**, que no viaja con el proyecto. Y aunque estuviera, la ruta `/home/ana/...` no existe en su disco.

El arreglo es hacer el proyecto autosuficiente:

1. Mover `ana-huellas.pretty` dentro de la carpeta del proyecto.
2. Declararla en la `fp-lib-table` **del proyecto** con la ruta `${KIPRJMOD}/ana-huellas.pretty`, de modo que la ruta sea relativa al proyecto, esté donde esté.
3. Lo mismo con los símbolos propios, si los hay, en la `sym-lib-table` del proyecto.

La moraleja va más allá de las bibliotecas: un proyecto de KiCad que solo funciona en un ordenador tiene dependencias escondidas. La prueba barata es la de Luis, hecha a propósito: copiar la carpeta a otro sitio (otro usuario, otro ordenador, un contenedor), abrirla y actualizar la placa desde el esquema, o pasarle `kicad-cli` en un servidor que solo tenga las bibliotecas oficiales. Las tablas generadas por el libro usan solo `${KICAD10_SYMBOL_DIR}` y `${KICAD10_FOOTPRINT_DIR}` por esa razón.
</details>

## Resumen

- Un proyecto de KiCad es una carpeta: `.kicad_pro` (JSON con las reglas y los ajustes), `.kicad_sch` (esquema), `.kicad_pcb` (placa) y las tablas `sym-lib-table` y `fp-lib-table` del proyecto.
- Todo menos el proyecto está en **S-expressions**: listas entre paréntesis, con longitudes en milímetros, la Y hacia abajo y los ángulos en grados en sentido antihorario. Un lector cabe en veinte líneas de Python.
- El esquema guarda una **copia de cada símbolo** y la placa una **copia de cada huella**: se abren sin bibliotecas, pero actualizar la placa desde el esquema sí las necesita.
- Las bibliotecas se encuentran por su **apodo** en las tablas; las rutas portátiles usan variables (`${KICAD10_FOOTPRINT_DIR}`, `${KIPRJMOD}`). Una biblioteca en la tabla global no viaja con el proyecto.
- La **netlist** une esquema y placa por referencias y **números de pin**; en la placa, la red de cada pad queda escrita en el fichero, y las pistas son segmentos con coordenadas.
- La posición de un pad se guarda en el sistema de la huella: en la placa hay que girarla y sumarle la posición de la huella.
- El **ERC** comprueba coherencia eléctrica en el esquema; el **DRC**, geometría contra reglas, conectividad y, con `--schematic-parity`, la correspondencia con el esquema. El relleno de las zonas se guarda en el fichero: sin `--refill-zones`, el DRC trabaja con el relleno viejo.
- `kicad-cli` hace ERC, DRC, netlist y ficheros de fabricación sin ventanas. El libro genera sus diseños desde Python con `tools/kicad` y los comprueba con `tools/check_designs_kicad.py`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un esquema de KiCad se puede abrir en un ordenador sin las bibliotecas con las que se dibujó, y qué riesgo tiene eso?</summary>

Porque el `.kicad_sch` lleva en su sección `lib_symbols` una copia de cada símbolo que usa, con sus pines, sus tipos eléctricos y su dibujo: el manual de KiCad dice que se incrusta para que el esquema no dependa de las bibliotecas del sistema. Lo mismo hace la placa con las huellas.

El riesgo es que la copia y la biblioteca **se separen**. Si alguien corrige un error en un símbolo de la biblioteca (un pin con el número cambiado, por ejemplo), los esquemas viejos siguen usando su copia con el error, y no se enteran hasta que alguien actualiza los símbolos desde la biblioteca. Al revés, si tú modificas la copia de tu esquema, la biblioteca no lo sabe. Por eso el ERC tiene una comprobación de que la copia coincide con la biblioteca, y por eso conviene revisarla al retomar un proyecto viejo: no para actualizar a ciegas, sino para ver qué cambió y decidir.
</details>

<details class="ej" markdown="1">
<summary>2. En la placa del proyecto del capítulo 6, la borna J1 está colocada en (106, 115) con un giro de 270°, y su pad 2 está en la huella en (5,08, 0). Calcula dónde cae en la placa y comprueba la función <code>en_placa</code> con giros de 90° y 270°.</summary>

Con la misma función, montando la huella como texto:

```python
j1 = parse('(footprint "J" (at 106 115 270) (pad "2" thru_hole oval (at 5.08 0 270)))')
print(en_placa(j1, hijos(j1, "pad")[0]))  # => (106.0, 120.08)
prueba = parse('(footprint "P" (at 0 0 90) (pad "1" smd rect (at 1 0 90)))')
print(en_placa(prueba, hijos(prueba, "pad")[0]))  # => (0.0, -1.0)
```

El pad 2 de J1 cae en (106, 120,08): 5,08 mm **por debajo** del origen. Tiene sentido: girar 270° en sentido antihorario es girar 90° en sentido horario, y en la pantalla eso lleva lo que estaba a la derecha hacia abajo. El segundo caso es la comprobación de signos: un punto a la derecha del origen, girado 90° en sentido antihorario, tiene que quedar **encima**, y encima, con la Y hacia abajo, es Y negativa: (0, −1). Si te hubiera salido (0, 1), tendrías los signos del seno de las matemáticas, que suponen la Y hacia arriba. El fichero de taladros que exporta KiCad, por cierto, usa la Y hacia arriba (lo verás en el capítulo 6): cada formato tiene su convenio y hay que mirarlo.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero te pasa una placa «revisada por IA»: le ha pedido a un asistente que ensanche todas las pistas de alimentación editando el .kicad_pcb, y el asistente ha cambiado el (width 0.25) de los segmentos de la red +5V por (width 1.5). El fichero se abre bien. ¿Qué comprobarías antes de mandarla a fabricar, y con qué órdenes?</summary>

Una edición de texto que cambia geometría sin el editor puede dejar la placa en un estado que el editor nunca habría permitido. Lo que hay que mirar:

1. **Separaciones.** Una pista que pasa de 0,25 a 1,5 mm crece 0,625 mm por cada lado: si tenía cerca un pad o una pista de otra red a menos de eso más la separación mínima, ahora la pisa o se queda corta de separación. Lo detecta el DRC: `clearance` o, si se tocan, `shorting_items`.
2. **Zonas.** Las zonas no se han vuelto a rellenar: el relleno guardado sigue teniendo el hueco de la pista de 0,25 mm, y la pista nueva se superpone al cobre de la zona. Hay que pasar el DRC con `--refill-zones` (y, si está bien, guardar el relleno nuevo con `--save-board` o abriendo la placa y rellenando).
3. **Cuellos en los pads.** Una pista de 1,5 mm que llega a un pad de 1 mm de un chip de paso fino puede tocar los pads vecinos. El DRC lo ve como separación.
4. **Que solo ha cambiado lo que debía.** `git diff` del `.kicad_pcb`: cada cambio tiene que ser un `width` de un segmento de `+5V`, y nada más.

Con órdenes: `kicad-cli pcb drc --schematic-parity --refill-zones --severity-all --exit-code-violations -o drc.rpt placa.kicad_pcb` y leer el informe entero, y `git diff --stat` y `git diff` para el punto 4. Y una comprobación que ninguna herramienta hace: si la pista se ensanchó porque lleva mucha corriente, ¿el resto del camino (vías, pads, conectores) aguanta esa corriente? Eso es del capítulo 7, no del DRC.
</details>
