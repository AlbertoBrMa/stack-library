# Del diseño al fabricante

El fabricante de placas no abre tu proyecto de KiCad. No sabe qué es un símbolo, una huella ni una regla de diseño: recibe un puñado de ficheros que describen, capa por capa, dónde tiene que quedar cobre, dónde máscara, dónde tinta y dónde un agujero, y con ellos programa sus máquinas. Si un detalle no está en esos ficheros, no existe; si está mal, se fabrica mal, exactamente como lo has pedido. Esos ficheros son el contrato entre tu diseño y la fábrica, y conviene saber leerlos.

Este capítulo los abre por dentro con un ejemplo real: el diseño `led-demo` del capítulo 3 (un LED, su resistencia y un conector en 30 × 20 mm), exportado con `kicad-cli` de KiCad 10.0.9. Leerás un Gerber línea a línea, y con Python; un fichero de taladros Excellon; la lista de materiales y las posiciones; compararás tus reglas con lo que el fabricante puede hacer; y verás qué es panelizar y qué revisar antes de pedir.

## Lo que le llega al fabricante

Desde la línea de órdenes, con el diseño de ejemplo (`books/pcb/designs/led-demo/`), basta con dos órdenes para los ficheros de la placa desnuda y otras dos para el montaje:

```bash
kicad-cli pcb export gerbers -o fab/ led-demo.kicad_pcb     # una capa por fichero
kicad-cli pcb export drill -o fab/ led-demo.kicad_pcb       # taladros (Excellon)
kicad-cli pcb export pos --format csv --units mm -o fab/led-demo-pos.csv led-demo.kicad_pcb
kicad-cli sch export bom -o fab/bom.csv led-demo.kicad_sch  # lista de materiales
```

Las dos primeras son las que ejecuta el comprobador de diseños del repositorio en cada diseño del libro (capítulo 3). La primera escribe un fichero por capa, veinticuatro con este diseño; al fabricante de la placa desnuda le importan estos (con las extensiones al estilo Protel que KiCad pone por omisión):

| Fichero | Capa | Qué es |
|---|---|---|
| `led-demo-F_Cu.gtl`, `led-demo-B_Cu.gbl` | `F.Cu`, `B.Cu` | cobre de las caras superior e inferior |
| `led-demo-F_Mask.gts`, `led-demo-B_Mask.gbs` | `F.Mask`, `B.Mask` | aberturas de la máscara de soldadura |
| `led-demo-F_Silkscreen.gto`, `led-demo-B_Silkscreen.gbo` | `F.Silkscreen`, `B.Silkscreen` | serigrafía |
| `led-demo-Edge_Cuts.gm1` | `Edge.Cuts` | contorno de la placa |
| `led-demo.drl` | — | taladros, en formato Excellon |
| `led-demo-job.gbrjob` | — | fichero de trabajo: qué es cada fichero y cómo es la placa |

Las capas de pasta (`F_Paste.gtp`, `B_Paste.gbp`) son para la plantilla del montaje (capítulo 23); en `led-demo`, toda de agujero pasante, salen vacías. El resto (`F_Fab`, `Courtyard`, `User_*`…) son documentación que el fabricante ignora.

![Diagrama de bloques del paquete de fabricación. A la izquierda, el diseño en KiCad, con el esquema y la placa. De la placa salen, por kicad-cli pcb export, los Gerber de cobre, máscara, serigrafía y contorno, el fichero de taladros Excellon y el fichero de trabajo, que van al fabricante de la placa desnuda; y los Gerber de pasta y el fichero de posiciones, que van al montador. Del esquema sale, por kicad-cli sch export bom, la lista de materiales, que también va al montador. El fabricante devuelve placas desnudas, que el montador puebla con los componentes.](figures/21-fab-data.svg "El paquete de fabricación: qué fichero sale de dónde y quién lo usa")

## Gerber: una película por capa

El formato Gerber nació para los **fotoplóteres**, que dibujaban cada capa sobre película fotográfica con un haz de luz que pasaba por una **apertura**, una ventanita de forma y tamaño fijos. Sabían hacer dos cosas: **destellar** (abrir el obturador un instante: queda la forma de la apertura, un pad) y **trazar** (moverse con el obturador abierto: queda una línea del ancho de la apertura, una pista).

Los fotoplóteres son historia, pero ese modelo sigue siendo el corazón del formato. Su evolución, según la especificación de Ucamco (revisión vigente, la 2026.05):

- **RS-274-D**, el Gerber «estándar» original, no llevaba las aperturas dentro del fichero: venían aparte. La especificación actual lo da por **revocado**.
- **RS-274X** (el Gerber «extendido») metió en el fichero las aperturas, las unidades y el formato de las coordenadas: se basta a sí mismo, y es la base de lo que se usa hoy.
- **X2** (revisión de febrero de 2014) añadió **atributos**: metadatos que dicen qué es cada fichero (cobre de la capa 1, máscara de la cara superior), qué función tiene cada apertura (pad de componente, pista, vía) y a qué red y a qué pad pertenece cada objeto. No cambian el dibujo; cambian lo que se sabe de él.
- **X3** (revisión 2020.09) añadió información de componentes: capas con la posición, el giro y la huella de cada componente, pensadas para el montaje.

KiCad 10 escribe Gerber X2 por omisión (`--no-x2` lo desactiva) y añade los atributos de red (`--no-netlist` los quita). En lo que sigue los verás todos.

## Un Gerber por dentro

Este es el Gerber de la cara superior de `led-demo`, tal como lo exporta KiCad 10.0.9. Primero, la cabecera:

```text
%TF.GenerationSoftware,KiCad,Pcbnew,10.0.9*%
%TF.CreationDate,2026-12-26T14:28:30+01:00*%
%TF.ProjectId,led-demo,6c65642d-6465-46d6-9f2e-6b696361645f,rev?*%
%TF.SameCoordinates,Original*%
%TF.FileFunction,Copper,L1,Top*%
%TF.FilePolarity,Positive*%
%FSLAX46Y46*%
G04 Gerber Fmt 4.6, Leading zero omitted, Abs format (unit mm)*
G04 Created by KiCad (PCBNEW 10.0.9) date 2026-12-26 14:28:30*
%MOMM*%
%LPD*%
G01*
```

Y el resto del fichero, sin tocar una coma, metido ya en una cadena de Python para leerlo en la sección siguiente:

```python
# El cuerpo del Gerber de la cara superior de led-demo (KiCad 10.0.9), sin la cabecera.
GERBER = """G04 APERTURE LIST*
%TA.AperFunction,ComponentPad*%
%ADD10R,1.800000X1.800000*%
%TD*%
%TA.AperFunction,ComponentPad*%
%ADD11C,1.800000*%
%TD*%
%TA.AperFunction,ComponentPad*%
%ADD12C,1.600000*%
%TD*%
%TA.AperFunction,ComponentPad*%
%ADD13R,1.700000X1.700000*%
%TD*%
%TA.AperFunction,ComponentPad*%
%ADD14C,1.700000*%
%TD*%
%TA.AperFunction,Conductor*%
%ADD15C,0.500000*%
%TD*%
G04 APERTURE END LIST*
D10*
%TO.P,D1,1*%
%TO.N,GND*%
X124000000Y-108730000D03*
D11*
%TO.P,D1,2*%
%TO.N,/LED_A*%
X121460000Y-108730000D03*
%TD*%
D12*
%TO.P,R1,1*%
%TO.N,+5V*%
X109000000Y-108730000D03*
%TO.P,R1,2*%
%TO.N,/LED_A*%
X116620000Y-108730000D03*
%TD*%
D13*
%TO.P,J1,1*%
%TO.N,+5V*%
X104000000Y-108730000D03*
D14*
%TO.P,J1,2*%
%TO.N,GND*%
X104000000Y-111270000D03*
%TD*%
%TO.N,/LED_A*%
D15*
X116620000Y-108730000D02*
X121460000Y-108730000D01*
%TO.N,+5V*%
X104000000Y-108730000D02*
X109000000Y-108730000D01*
%TD*%
M02*
"""
```

Se lee de arriba abajo, como un programa para el plóter. Cada orden acaba en `*`; las que van entre `%` son las «extendidas», que configuran el estado, y el resto dibujan.

**La cabecera.** Las líneas `%TF…*%` son atributos de fichero (X2): quién lo generó, de qué proyecto, que comparte coordenadas con los demás ficheros del juego (`SameCoordinates`), qué capa es (`Copper,L1,Top`: cobre, primera capa, cara superior) y su polaridad (`Positive`: lo que se dibuja es cobre). `%FSLAX46Y46*%` fija el formato de las coordenadas: ceros a la izquierda omitidos (`L`), coordenadas absolutas (`A`), y 4 cifras enteras y 6 decimales en X y en Y. `%MOMM*%` dice que la unidad es el milímetro. `%LPD*%` pone la polaridad de dibujo en «oscuro» (lo que se dibuja añade, no borra) y `G01` el modo de trazo en línea recta. Las líneas `G04` son comentarios.

**Las aperturas.** Cada `%ADDnn…*%` define una apertura y le da un número `D` a partir de 10. `R,1.800000X1.800000` es un rectángulo de 1,8 × 1,8 mm (el pad cuadrado del LED, que marca el cátodo); `C,1.800000` es un círculo de 1,8 mm de diámetro. La última, `D15`, un círculo de 0,5 mm, es la «pluma» con la que se trazan las pistas: el ancho de pista por defecto de las reglas del libro. Antes de cada una, `%TA.AperFunction…*%` dice para qué sirve (pad de componente o conductor), y `%TD*%` borra el atributo para que no se pegue a la siguiente.

**Los objetos.** `D10*` selecciona la apertura 10; `%TO.P,D1,1*%` y `%TO.N,GND*%` son atributos de objeto: lo que se dibuje a continuación es el pad 1 de D1 y pertenece a la red GND. `X124000000Y-108730000D03*` destella la apertura actual en ese punto. Más abajo, `D02` mueve el punto actual sin dibujar y `D01` traza desde el punto actual hasta el nuevo con la apertura seleccionada: las dos pistas de la placa son dos parejas `D02`/`D01`. `M02*` termina el fichero.

Las coordenadas son enteros: con 6 decimales, la unidad es la millonésima de milímetro, el nanómetro. Y la Y sale negativa: KiCad dibuja con la Y hacia abajo, como la pantalla, y el Gerber usa la convención matemática, con la Y hacia arriba, así que la exportación cambia el signo.

```python
def coordenada(texto, decimales=6):
    """Coordenada de un Gerber con ceros a la izquierda omitidos, en la unidad del fichero."""
    return int(texto) / 10**decimales


print(coordenada("124000000"), coordenada("-108730000"))  # => 124.0 -108.73
print(coordenada("1"), "mm de resolución")  # => 1e-06 mm de resolución
print(coordenada("9999999999"), "mm de coordenada máxima")  # => 9999.999999 mm de coordenada máxima
```

Un nanómetro es mucho más de lo que reproduce cualquier fábrica, pero no cuesta nada y evita que los redondeos se acumulen; las cuatro cifras enteras dan hasta casi 10 metros de placa.

![Dibujo, a escala, de lo que describe el Gerber de la cara superior de led-demo. Seis destellos: un cuadrado de 1,7 mm (D13, pad 1 de J1, +5V) en 104; −108,73; un círculo de 1,7 mm (D14, pad 2 de J1, GND) en 104; −111,27; dos círculos de 1,6 mm (D12, pads 1 y 2 de R1) en 109 y 116,62; un círculo de 1,8 mm (D11, pad 2 de D1, /LED_A) en 121,46 y un cuadrado de 1,8 mm (D10, pad 1 de D1, GND) en 124, todos a −108,73. Dos trazos con la apertura D15, un círculo de 0,5 mm: de J1-1 a R1-1 (red +5V) y de R1-2 a D1-2 (red /LED_A). Cada objeto lleva rotuladas su apertura y su red; los trazos llevan además la orden D02 seguida de D01, y una nota recuerda que los destellos son D03. Una barra de escala marca 1 mm.](figures/21-gerber-front-copper.svg "El Gerber de la cara superior de led-demo, dibujado a partir de sus propias órdenes")

## Leer un Gerber con Python

Para entender un formato, nada como escribir un lector. Este lee lo que KiCad pone en un Gerber de cobre sencillo como el de arriba: aperturas rectangulares y circulares, atributos de pad y de red, destellos y trazos rectos. No entiende arcos (`G02`/`G03`), regiones (`G36`/`G37`, más abajo), macros de apertura (`AM`) ni otros formatos de coordenadas: es un lector de juguete, del tamaño del ejemplo.

```python
import re


def leer_gerber(texto):
    """Aperturas, destellos y trazos de un Gerber de cobre sencillo (mm, formato 4.6)."""
    aperturas, destellos, trazos = {}, [], []
    actual, punto, pad, red = None, (0.0, 0.0), None, None
    for orden in re.findall(r"%[^%]*%|[^%*\s][^*]*\*", texto):
        orden = orden.strip("%*")
        if m := re.fullmatch(r"ADD(\d+)([RC]),([\d.]+)(?:X([\d.]+))?\*?", orden):
            numero, forma, ancho, alto = m.groups()
            aperturas[int(numero)] = (forma, float(ancho), float(alto or ancho))
        elif m := re.fullmatch(r"TO\.P,([^,]+),([^,*]+)\*?", orden):
            pad = f"{m[1]}-{m[2]}"
        elif m := re.fullmatch(r"TO\.N,([^*]+)\*?", orden):
            red = m[1]
        elif orden.startswith("TD"):
            pad = red = None
        elif m := re.fullmatch(r"D(\d\d+)", orden):
            actual = int(m[1])
        elif m := re.fullmatch(r"X(-?\d+)Y(-?\d+)D0([123])", orden):
            nuevo = (coordenada(m[1]), coordenada(m[2]))
            if m[3] == "3":
                destellos.append((pad, red, nuevo, aperturas[actual]))
            elif m[3] == "1":
                trazos.append((red, punto, nuevo, aperturas[actual][1]))
            punto = nuevo
    return aperturas, destellos, trazos


aperturas, destellos, trazos = leer_gerber(GERBER)
print(len(aperturas), "aperturas,", len(destellos), "destellos,", len(trazos), "trazos")  # => 6 aperturas, 6 destellos, 2 trazos
print(destellos[0])  # => ('D1-1', 'GND', (124.0, -108.73), ('R', 1.8, 1.8))
print(trazos[1])  # => ('+5V', (104.0, -108.73), (109.0, -108.73), 0.5)
redes = sorted({red for _, red, _, _ in destellos})
print(redes)  # => ['+5V', '/LED_A', 'GND']
```

El detalle que importa está en la última línea: **los atributos X2 llevan la lista de redes dentro del Gerber**. Sin ellos, el fabricante tendría que deducir qué pads están unidos siguiendo el cobre, y no tendría con qué comparar. Con ellos sabe qué pads deberían estar unidos según tu diseño y puede comprobar, al probar eléctricamente la placa desnuda, que el cobre fabricado coincide. KiCad exporta además esa lista en el formato clásico de las máquinas de prueba, IPC-D-356 (`kicad-cli pcb export ipcd356`); esto es lo que sale con `led-demo`:

```text
P  JOB   led-demo
P  CODE  00
P  UNITS CUST 0
P  arrayDim   N
P  VER   IPC-D-356A
P  IMAGE PRIMARY
317+5V              R1    -1    D0315PA00X+042913Y-042807X0630Y0000R000 S0
317+5V              J1    -1    D0394PA00X+040945Y-042807X0669Y0669R000 S0
317/LED_A           D1    -2    D0354PA00X+047819Y-042807X0709Y0000R180 S0
317/LED_A           R1    -2    D0315PA00X+045913Y-042807X0630Y0000R000 S0
317GND              D1    -1    D0354PA00X+048819Y-042807X0709Y0709R180 S0
317GND              J1    -2    D0394PA00X+040945Y-043807X0669Y0000R000 S0
999
```

Una línea por pad: la red, el componente y el pad, el taladro (`D0315` son 0,0315 pulgadas, los 0,8 mm de R1), la posición (en diezmilésimas de pulgada: `X+042913` son 4,2913 pulgadas, 109 mm) y el tamaño del pad. El formato viene de la época de las pulgadas, y se nota.

## Regiones, polaridad y las otras capas

El plano de masa de la cara inferior no se puede dibujar con destellos y trazos. Para eso está la **región**: un contorno cerrado que se rellena. En el Gerber de `B.Cu`, después de los pads, aparece así (primeras y últimas líneas):

```text
%TA.AperFunction,Conductor*%
%TO.N,GND*%
G36*
X129442539Y-100520185D02*
G01*
X129488294Y-100572989D01*
X129499500Y-100624500D01*
X129499500Y-119375500D01*
...
X100624500Y-100500500D01*
X129375500Y-100500500D01*
X129442539Y-100520185D01*
G37*
```

`G36` abre la región, los `D01` añaden lados y `G37` la cierra y la rellena. Este contorno tiene 378 vértices: el rectángulo retranqueado y los huecos y alivios térmicos alrededor de los pads, ya calculados por KiCad; el fabricante recibe el polígono hecho. El plano acaba en X = 100,5 mm, medio milímetro dentro del borde (X = 100): la regla `copper_edge_clearance` del libro.

**La máscara** es una capa en negativo (`%TF.FilePolarity,Negative*%`): lo que se dibuja son las **aberturas**, donde el cobre quedará al aire para soldar. En `led-demo` miden lo mismo que los pads, porque el diseño deja la expansión de la máscara en cero (`pad_to_mask_clearance 0`); muchos fabricantes ajustan las aberturas a su proceso. Lo que sí es cosa tuya es la franja de máscara **entre** aberturas vecinas: si es más estrecha de lo que el fabricante imprime, desaparece, y entre los pads de un chip de paso fino el estaño puede hacer puentes (capítulo 23).

**La serigrafía** llega como trazos: el texto «LED demo» viaja como segmentos dibujados con una apertura de 0,15 mm, no como letras de una fuente. Y **el contorno** (`Edge_Cuts.gm1`, `Profile`) son cuatro trazos que no se fabrican: marcan por dónde fresar.

## Los taladros: Excellon

Los agujeros no van en un Gerber, sino en un fichero de taladros en formato **Excellon**, que viene de las taladradoras de control numérico de la empresa del mismo nombre. No tiene una especificación única y moderna como el Gerber; Ucamco publica una versión ordenada y recortada, el formato XNC (revisión 2021.11), que describe las órdenes básicas. Este es el de `led-demo`, completo:

```text
M48
; DRILL file KiCad 10.0.9 date 2026-12-26T14:28:34
; FORMAT={-:-/ absolute / metric / decimal}
; #@! TF.CreationDate,2026-12-26T14:28:34+01:00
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
%
G90
G05
T1
X109.0Y-108.73
X116.62Y-108.73
T2
X121.46Y-108.73
X124.0Y-108.73
T3
X104.0Y-108.73
X104.0Y-111.27
M30
```

`M48` abre la cabecera; `METRIC` fija los milímetros; cada `TnCd` declara una herramienta con su diámetro (T1, broca de 0,8 mm; T3, de 1 mm), y `%` cierra la cabecera. En el cuerpo, `G05` pone la máquina en modo taladro, `Tn` cambia de broca y cada `X…Y…` es un agujero. `M30` termina. `FMAT,2` y `G90` (coordenadas absolutas) son órdenes del Excellon clásico que el XNC ya no necesita, y las líneas `; #@! TF…` son los mismos atributos X2 del Gerber metidos como comentarios: el fichero es de agujeros metalizados y no metalizados mezclados (`MixedPlating`) y va de la capa 1 a la 2. `--excellon-separate-th` los separa en dos ficheros, que es lo que piden algunos fabricantes.

Dos detalles. Las coordenadas van en decimal (`X109.0`), con la misma Y negativa que el Gerber: el taladro y el cobre comparten origen y se alinean solos. Y los diámetros son los del agujero **terminado**, el que queda después de metalizar sus paredes: es lo que pone el campo de taladro de cada pad en KiCad, y el fabricante elige una broca algo mayor para que, tras depositar el cobre en las paredes, quede ese diámetro.

Con el Gerber y el taladro juntos se puede calcular el **anillo** de cada pad, el cobre que queda alrededor del agujero (capítulo 8):

```python
EXCELLON = {"T1": 0.8, "T2": 0.9, "T3": 1.0}
AGUJEROS = {"T1": [(109.0, -108.73), (116.62, -108.73)],
            "T2": [(121.46, -108.73), (124.0, -108.73)],
            "T3": [(104.0, -108.73), (104.0, -111.27)]}

anillos = {}
for herramienta, puntos in AGUJEROS.items():
    for punto in puntos:
        pad, _, _, (forma, ancho, alto) = next(d for d in destellos if d[2] == punto)
        anillos[pad] = round((min(ancho, alto) - EXCELLON[herramienta]) / 2, 3)
print(anillos)  # => {'R1-1': 0.4, 'R1-2': 0.4, 'D1-2': 0.45, 'D1-1': 0.45, 'J1-1': 0.35, 'J1-2': 0.35}
```

El más justo es el del conector, 0,35 mm. Con lo que piden los fabricantes de la sección siguiente, de sobra.

## Las tolerancias del agujero y del pin

Un agujero de 1 mm no sale de 1 mm. Según su página de capacidades, JLCPCB da para los agujeros metalizados una tolerancia de **+0,13/−0,08 mm**; PCBWay, en su página de tolerancias, **±0,08 mm**. ¿Entra el pin de la tira de 2,54 mm en el peor caso? Los pines cuadrados habituales de estas tiras miden 0,64 mm de lado (0,025 pulgadas), y lo que tiene que pasar por el agujero es su diagonal:

```python
pin = 0.64
diagonal = round(pin * 2**0.5, 3)
agujero_min = 1.0 - 0.08
print(diagonal, agujero_min, round(agujero_min - diagonal, 3))  # => 0.905 0.92 0.015
```

Quince micras de holgura en el peor caso: entra, pero justo, y por eso la huella de la biblioteca de KiCad no usa un taladro menor. Una huella propia con 0,9 mm «porque el pin mide 0,64» no admite el pin en ninguna placa. Es la cuenta que el capítulo 5 pedía hacer con el dibujo del encapsulado delante, ahora con las tolerancias del fabricante.

## El fichero de trabajo

El `led-demo-job.gbrjob` es un JSON con lo que un operador de la fábrica necesita saber antes de abrir los Gerber: qué es cada fichero, cómo es la placa y qué reglas se usaron. Un extracto:

```text
"GeneralSpecs": {
  "ProjectId": {"Name": "led-demo", "GUID": "6c65642d-6465-46d6-9f2e-6b696361645f", "Revision": "rev?"},
  "Size": {"X": 30.1, "Y": 20.1},
  "LayerNumber": 2,
  "BoardThickness": 1.6,
  "Finish": "None"
},
"DesignRules": [{"Layers": "Outer", "PadToPad": 0.25, "PadToTrack": 0.25, "TrackToTrack": 0.25,
                 "MinLineWidth": 0.5, "TrackToRegion": 0.25, "RegionToRegion": 0.25}],
```

El tamaño, 30,1 × 20,1 mm, es el del contorno más el grosor de su línea de 0,1 mm. Al final va el apilado por omisión de KiCad: máscaras de 0,01 mm, cobre de 0,035 mm y 1,51 mm de FR-4 (la placa de referencia del capítulo 8 toma unos 1,53 mm; el que vale es el de tu fabricante). `"rev?"` sale cuando el proyecto no tiene número de revisión: pónselo, y viajará en cada Gerber.

Con el fichero de trabajo, una comprobación previa es casi gratis. Esta mira que estén las dos capas de cobre, las dos máscaras y el contorno (con `json`, sobre la lista de ficheros que da el propio `.gbrjob`):

```python
import json

JOB = json.loads("""{"GeneralSpecs": {"LayerNumber": 2, "BoardThickness": 1.6},
 "FilesAttributes": [
  {"Path": "led-demo-F_Cu.gtl", "FileFunction": "Copper,L1,Top", "FilePolarity": "Positive"},
  {"Path": "led-demo-B_Cu.gbl", "FileFunction": "Copper,L2,Bot", "FilePolarity": "Positive"},
  {"Path": "led-demo-F_Mask.gts", "FileFunction": "SolderMask,Top", "FilePolarity": "Negative"},
  {"Path": "led-demo-B_Mask.gbs", "FileFunction": "SolderMask,Bot", "FilePolarity": "Negative"},
  {"Path": "led-demo-F_Silkscreen.gto", "FileFunction": "Legend,Top", "FilePolarity": "Positive"},
  {"Path": "led-demo-Edge_Cuts.gm1", "FileFunction": "Profile", "FilePolarity": "Positive"}]}""")


def falta_algo(job):
    funciones = {f["FileFunction"] for f in job["FilesAttributes"]}
    capas = job["GeneralSpecs"]["LayerNumber"]
    pedidas = {f"Copper,L{n}," + ("Top" if n == 1 else "Bot" if n == capas else "Inr")
               for n in range(1, capas + 1)}
    pedidas |= {"SolderMask,Top", "SolderMask,Bot", "Profile"}
    return sorted(pedidas - funciones)


print(falta_algo(JOB))  # => []
JOB["FilesAttributes"].pop()
print(falta_algo(JOB))  # => ['Profile']
```

Olvidar el contorno, o mandar los Gerber de una versión y el taladro de otra, son errores clásicos; el comprobador de diseños del repositorio hace una comprobación parecida sobre lo que genera.

## La lista de materiales y las posiciones

Si la placa la monta otro (o una máquina), hacen falta dos ficheros más. La **lista de materiales** (BOM) sale del esquema, porque es allí donde están los valores; con `led-demo` y las columnas por omisión de `kicad-cli sch export bom`:

```text
"Refs","Value","Footprint","Qty","DNP"
"D1","rojo","LED_THT:LED_D5.0mm","1",""
"J1","5 V","Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical","1",""
"R1","470","Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal","1",""
```

Para un montador no basta: «470» no dice potencia ni tolerancia, y «rojo» no es un LED que se pueda comprar. Hay que añadir al esquema un campo con la referencia del fabricante del componente y exportarlo (`--fields`). `DNP` (*do not populate*) marca lo que va en la placa pero no se monta.

El **fichero de posiciones** sale de la placa: dónde está cada componente, girado cuánto y en qué cara.

```text
Ref,Val,Package,PosX,PosY,Rot,Side
"D1","rojo","LED_D5.0mm",124.000000,-108.730000,180.000000,top
"J1","5 V","PinHeader_1x02_P2.54mm_Vertical",104.000000,-108.730000,0.000000,top
"R1","470","R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal",109.000000,-108.730000,0.000000,top
```

Otra vez la Y negativa, y el origen en la esquina de la hoja, a 100 mm del contorno. Los montadores prefieren posiciones relativas a la placa: para eso KiCad tiene un origen auxiliar que `--use-drill-file-origin` aplica a los Gerber, el taladro y las posiciones (úsalo en todos o en ninguno). El giro de 180° de D1 viene del `build.py`; cada montador lo interpreta respecto a una orientación de referencia del encapsulado, y los desacuerdos en esa referencia son una fuente clásica de componentes montados del revés.

Una comprobación que merece la pena antes de enviar nada: que la BOM y las posiciones hablen de los mismos componentes.

```python
BOM = {"D1": "rojo", "J1": "5 V", "R1": "470"}
POS = {"D1": ("rojo", 124.0, -108.73, 180.0), "J1": ("5 V", 104.0, -108.73, 0.0),
       "R1": ("470", 109.0, -108.73, 0.0)}

solo_bom, solo_pos = sorted(BOM.keys() - POS.keys()), sorted(POS.keys() - BOM.keys())
valores = [ref for ref in BOM.keys() & POS.keys() if BOM[ref] != POS[ref][0]]
print(solo_bom, solo_pos, valores)  # => [] [] []
```

En este libro no puede fallar, porque la paridad con el esquema del DRC lo impide antes; en un proyecto con prisas es lo primero que se rompe.

## Las reglas del fabricante

Las reglas que comprueba el DRC (capítulo 22) no salen de la nada: tienen que ser **iguales o más prudentes** que lo que el fabricante puede hacer. Lo que publican dos fabricantes de prototipos baratos para una placa estándar de dos capas de FR-4 con cobre de 1 oz, consultado en sus páginas de capacidades en diciembre de 2026 (cambian con el tiempo: míralas el día que pidas):

| Parámetro | JLCPCB | PCBWay | Reglas del libro |
|---|---|---|---|
| Ancho de pista mínimo | 0,10 mm | 0,10 mm | 0,25 mm |
| Separación mínima | 0,10 mm | 0,10 mm | 0,25 mm |
| Taladro mínimo | 0,15 mm | 0,2 mm | 0,3 mm |
| Anillo mínimo (agujeros de componente) | 0,18 mm (recomienda 0,25) | 0,15 mm | 0,15 mm (vías) |
| Cobre al borde fresado | 0,2 mm | 0,25 mm (0,3 normal) | 0,5 mm |
| Tolerancia del agujero metalizado | +0,13/−0,08 mm | ±0,08 mm | — |
| Tolerancia del contorno fresado | ±0,2 mm | ±0,2 mm | — |
| Línea mínima de serigrafía | 0,15 mm | 0,15 mm | — |
| Altura mínima del texto | 1,0 mm | 0,8 mm | — |
| Puente mínimo de máscara (verde) | 0,10 mm | — | — |

PCBWay recomienda además pistas y separaciones de 0,15 mm o más para no pagar extra, y cobra aparte los taladros menores de 0,3 mm. Las reglas de la API de diseños del libro (columna de la derecha) son deliberadamente prudentes: dejan margen en todo menos en un sitio, que se ve mejor con una cuenta que lista, para cada fabricante, las reglas del libro que quedan por debajo de lo que pide:

```python
LIBRO = {"pista": 0.25, "separacion": 0.25, "taladro": 0.3, "anillo": 0.15, "borde": 0.5}
FABRICANTES = {
    "JLCPCB": {"pista": 0.10, "separacion": 0.10, "taladro": 0.15, "anillo": 0.18, "borde": 0.2},
    "PCBWay": {"pista": 0.10, "separacion": 0.10, "taladro": 0.2, "anillo": 0.15, "borde": 0.25},
}
sin_margen = {nombre: [k for k in LIBRO if LIBRO[k] < capacidad[k]]
              for nombre, capacidad in FABRICANTES.items()}
print(sin_margen)  # => {'JLCPCB': ['anillo'], 'PCBWay': []}
```

El anillo de 0,15 mm de las reglas del libro es el de las **vías** (en KiCad, `min_via_annular_width`), y para vías JLCPCB admite mucho menos (vías de 0,25 mm de diámetro con taladro de 0,15 mm). Pero para los agujeros de componente pide 0,18 mm como mínimo absoluto y recomienda 0,25. Los pads de `led-demo` tienen entre 0,35 y 0,45, así que no hay problema; una huella propia con anillos de 0,15 mm sí lo tendría con ese fabricante, aunque pasara el DRC. Es el patrón general: **el DRC solo sabe lo que le dices**, y las reglas se copian de la página del fabricante que vas a usar, no de otro diseño.

Otro detalle: la serigrafía de `led-demo` usa una línea de 0,15 mm y texto de 1 mm, exactamente el mínimo de JLCPCB en los dos casos. KiCad tiene reglas para la serigrafía y la máscara (`silk_over_copper`, `solder_mask_bridge`, `text_height`); el trabajo es darles los valores del fabricante.

## Panelizar

Las placas pequeñas no se fabrican ni se montan sueltas: el fabricante agrupa muchas en un panel, y una línea de montaje necesita un tamaño mínimo y bordes libres para sujetarlo. Panelizar es colocar varias copias en un marco, con:

- **Rieles**: franjas de material sin componentes en dos lados, por donde las máquinas agarran el panel.
- **Fiduciales**: marcas de cobre redondas, sin máscara, que la cámara de la máquina de montaje usa para saber dónde está exactamente el panel.
- **Separación** entre placas, de dos maneras. El **corte en V** (*V-score*): una ranura en V por las dos caras que deja una lámina fina de material, y la placa se parte doblándola; solo admite líneas rectas que crucen el panel entero, y deja el borde basto. Las **pestañas** (*tabs*) con **mordiscos de ratón** (*mouse bites*): las placas se recortan con fresa, y quedan unidas al marco por pestañas perforadas con una fila de agujeros pequeños; admite contornos de cualquier forma, y al romperlas queda un borde con restos de los agujeros.

![Vista en planta de dos paneles. Arriba, un panel con corte en V: seis placas de led-demo en dos filas de tres, pegadas unas a otras, con líneas discontinuas de corte en V que cruzan el panel de lado a lado, y dos rieles, arriba y abajo, cada uno con un fiducial en el centro y dos agujeros de sujeción en los extremos. Abajo, un panel con pestañas y los mismos rieles: las seis placas separadas por un hueco fresado, cada una unida al marco y a sus vecinas por pestañas con una fila de agujeros pequeños, los mordiscos de ratón. Una nota dice que el corte en V solo admite rectas que crucen todo el panel y que las pestañas admiten cualquier contorno.](figures/21-panel.svg "Dos maneras de panelizar seis placas de led-demo: corte en V y pestañas con mordiscos de ratón")

El corte en V empeora la tolerancia del contorno: ±0,4 mm en JLCPCB y ±0,5 mm en PCBWay, frente a ±0,2 mm fresando. Y al partir el panel el material se dobla justo en la línea, así que pistas y componentes se alejan de ella. `kicad-cli` no paneliza (mira `kicad-cli pcb --help`): o lo hace el fabricante, lo normal en prototipos, o una herramienta aparte como KiKit.

## Qué revisar antes de pedir

El DRC limpio es la condición necesaria, no la suficiente. Una lista corta, en el orden en que suelen fallar las cosas:

1. **Abre los Gerber en un visor** (GerbView, que viene con KiCad, u otro): lo que ves es lo que se fabricará. Capa a capa: cobre donde debe, planos rellenos (un plano sin rellenar puede salir vacío; `--check-zones` los rellena antes de exportar), contorno cerrado y serigrafía fuera de los pads.
2. **Comprueba el juego de ficheros**: todas las capas de cobre, las dos máscaras, el contorno y el taladro, de la misma versión. El fichero de trabajo lo dice.
3. **Copia las reglas del fabricante** en el DRC y vuelve a pasarlo, incluidas las de serigrafía y máscara.
4. **Mira el apilado y el acabado** que pides: una impedancia controlada (capítulo 13) solo vale con el apilado del fabricante.
5. **Para el montaje**, cruza la BOM con las posiciones y revisa la cara y el giro de los componentes polarizados.
6. **Pon una revisión** en el proyecto y en la serigrafía.

## En la mesa

Necesitas el repositorio con KiCad 10 instalado y, si los tienes, un calibre y un juego de varillas calibradas (galgas de clavija). Fabricar `led-demo` es opcional: cinco placas de 30 × 20 mm cuestan poco en cualquier fabricante de prototipos, pero vale igual una placa de otro proyecto que ya tengas.

1. Exporta los ficheros de fabricación de `led-demo` con las cuatro órdenes del principio y ábrelos en GerbView. Comprueba con su herramienta de medir la distancia entre los centros de los pads de R1 (7,62 mm, el paso de la huella) y que el plano de la cara inferior se detiene a 0,5 mm del borde.
2. Pasa el lector de Gerber de este capítulo sobre tu `F_Cu.gtl` y comprueba que da las mismas seis aperturas y los mismos destellos. Si la versión de KiCad es otra, pueden cambiar los números de las aperturas o el orden; los pads, las redes y las posiciones no.
3. Con una placa fabricada en la mano, mide los agujeros con las varillas (la mayor que entra) y el contorno y el grueso con el calibre, y compáralos con las tolerancias:

```python
def margen(nominal, menos, mas):
    return f"{nominal - menos:.2f} a {nominal + mas:.2f} mm"

print("agujero de 1 mm, JLCPCB:", margen(1.0, 0.08, 0.13))  # => agujero de 1 mm, JLCPCB: 0.92 a 1.13 mm
print("agujero de 0,8 mm, PCBWay:", margen(0.8, 0.08, 0.08))  # => agujero de 0,8 mm, PCBWay: 0.72 a 0.88 mm
print("contorno de 30 mm fresado:", margen(30.0, 0.2, 0.2))  # => contorno de 30 mm fresado: 29.80 a 30.20 mm
print("grueso de 1,6 mm (±10 %):", margen(1.6, 0.16, 0.16))  # => grueso de 1,6 mm (±10 %): 1.44 a 1.76 mm
```

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Paso entre los pads de R1 | 7,62 mm | huella `R_Axial_DIN0207…P7.62mm` |
| Plano de masa al borde | 0,5 mm | regla `copper_edge_clearance` del libro |
| Agujero de J1 (1 mm) | 0,92 a 1,13 mm | tolerancia de JLCPCB; ±0,08 en PCBWay |
| Contorno | 29,8 a 30,2 × 19,8 a 20,2 mm | tolerancia del fresado, ±0,2 mm |
| Grueso de la placa | 1,44 a 1,76 mm | ±10 % de JLCPCB para placas de 1 mm o más |

La placa medida con un calibre normal incluye la máscara y el acabado de los pads; el grueso que da el fabricante es el de la placa. Unas centésimas de más no son un defecto.

## Avería

Llegan diez placas de un diseño propio con una tira de pines de 2,54 mm. En algunas, dos o tres pines de la tira se sueldan mal: el estaño no rodea el pin por un lado, y uno de los pines falla de forma intermitente cuando se mueve el cable. Mirando con lupa, en esos pads el cobre forma una media luna: por un lado, el agujero llega hasta el borde del pad. Las medidas:

- Pads redondos de 1,2 mm de diámetro, taladro de 1,0 mm en la huella (dibujada a mano, «para que quepan más juntos»).
- Con las varillas, los agujeros de los pads malos miden 1,08 mm; los buenos, entre 1,02 y 1,05.
- El DRC del proyecto estaba limpio, con el anillo mínimo bajado a 0,1 mm porque daba avisos.
- Placas de JLCPCB.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El anillo nominal de la huella era muy pequeño, y la tolerancia del agujero se lo ha comido:

```python
pad, taladro = 1.2, 1.0
print(round((pad - taladro) / 2, 3), "mm de anillo en el diseño")  # => 0.1 mm de anillo en el diseño
print(round((pad - 1.08) / 2, 3), "mm con el agujero medido")  # => 0.06 mm con el agujero medido
print(round((pad - (taladro + 0.13)) / 2, 3), "mm en el peor caso de la tolerancia")  # => 0.035 mm en el peor caso de la tolerancia
```

Con el agujero medido quedan 0,06 mm de anillo si la broca cae centrada. No cae exactamente centrada: un descentrado de unas pocas centésimas, del orden de lo que se desplaza cualquier taladro respecto al cobre, basta para que el agujero rompa el anillo por un lado. Eso es la media luna. El pin queda soldado solo por el lado con cobre y la unión se agrieta al mover el cable.

El error no es de la fábrica, que ha entregado agujeros dentro de su tolerancia (1,08 mm está entre 0,92 y 1,13), sino del diseño: un anillo de 0,1 mm cuando ese fabricante pide 0,18 mm como mínimo absoluto y recomienda 0,25 para los agujeros de componente. Y el DRC no lo vio porque se le bajó la regla para que dejara de avisar: el aviso era justo el diagnóstico.

La solución: la huella de la biblioteca de KiCad (pads de 1,7 mm y taladro de 1 mm, anillo de 0,35 mm) y la regla de anillo copiada de la página del fabricante. Si de verdad hace falta apretar los pads, la salida es hacerlos ovalados (más largos en la dirección en que hay sitio), no reducir el anillo.
</details>

## Resumen

- El fabricante no abre KiCad: recibe un Gerber por capa (cobre, máscara, serigrafía, contorno), un fichero de taladros Excellon y, en X2, un fichero de trabajo. Para el montaje, además, la pasta, la BOM y las posiciones.
- Un Gerber es un programa para un plóter: define **aperturas** (`%ADD…`), las **destella** (`D03`) para los pads y las **arrastra** (`D02`/`D01`) para las pistas; los planos son **regiones** (`G36`/`G37`) ya calculadas por KiCad. Coordenadas enteras en nanómetros (formato 4.6 en mm) y con la Y hacia arriba.
- Los atributos X2 dicen qué es cada fichero, para qué sirve cada apertura y a qué red y pad pertenece cada objeto: con ellos el fabricante puede comprobar el cobre contra tu lista de redes. KiCad la exporta también en IPC-D-356.
- La máscara es una capa en negativo (se dibujan las aberturas); la serigrafía viaja como trazos; el contorno marca por dónde se fresa.
- El Excellon declara brocas con su diámetro terminado y lista los agujeros; junto con el Gerber da el anillo de cada pad.
- Las tolerancias del fabricante (+0,13/−0,08 mm en los agujeros metalizados de JLCPCB, ±0,08 en PCBWay) deciden si un pin entra o si un anillo se rompe: el pin cuadrado de 0,64 mm de una tira deja quince micras de holgura en un agujero de 1 mm en el peor caso.
- Las reglas del DRC se copian de la página del fabricante. El DRC solo sabe lo que le dices.
- Las placas pequeñas se panelizan con corte en V (solo rectas, borde basto) o con pestañas y mordiscos de ratón (cualquier contorno). `kicad-cli` no paneliza.
- Antes de pedir: visor de Gerber, juego de ficheros completo, reglas del fabricante, apilado, BOM cruzada con posiciones y número de revisión.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el Gerber de la cara superior de led-demo, ¿qué pasaría si se borrara la línea «D15*»? ¿Y si se cambiara «%MOMM*%» por «%MOIN*%»?</summary>

Sin `D15*`, la apertura seleccionada al llegar a las pistas seguiría siendo la última usada, `D14`, el círculo de 1,7 mm del pad 2 de J1: las pistas saldrían de 1,7 mm en lugar de 0,5 y se comerían la separación con todo lo que tienen cerca. El Gerber es un programa con estado.

Con `%MOIN*%`, coordenadas y tamaños se leerían en pulgadas: la placa saldría 25,4 veces más grande y muy lejos del origen. Nada en el fichero lo impide; un visor lo enseñaría al momento, y por eso el primer punto de la revisión es abrir los Gerber en uno.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función que, con los destellos y los trazos del lector de Gerber, compruebe que cada trazo empieza y acaba en un pad de su misma red.</summary>

Basta con buscar, para cada extremo de cada trazo, un destello en el mismo punto y comprobar su red:

```python
def trazos_huerfanos(destellos, trazos):
    pads = {punto: red for _, red, punto, _ in destellos}
    return [(red, a, b) for red, a, b, _ in trazos if pads.get(a) != red or pads.get(b) != red]


print(trazos_huerfanos(destellos, trazos))  # => []
print(trazos_huerfanos(destellos, [("GND", (104.0, -108.73), (109.0, -108.73), 0.5)]))  # => [('GND', (104.0, -108.73), (109.0, -108.73))]
```

Con `led-demo` no hay ninguno. El segundo caso, una pista de GND entre dos pads de +5V, sale señalado: es exactamente el tipo de comprobación que permiten los atributos de red de X2, y lo que hace en grande la prueba eléctrica del fabricante. En una placa real habría que contemplar además los trazos que acaban en una vía o en otro trazo (una pista con codos son varios trazos encadenados), y comparar puntos con un margen en lugar de con igualdad exacta.
</details>

<details class="ej" markdown="1">
<summary>3. Vas a pedir la placa del ATmega328P del capítulo 16, con un TQFP-32 de 0,8 mm de paso, a un fabricante que pide 0,10 mm de puente de máscara en verde y 0,13 mm en negro. Si la máscara se agranda 0,05 mm por cada lado de cada pad, ¿qué color puedes elegir?</summary>

El puente de máscara entre dos pads vecinos es el paso menos el ancho del pad menos lo que crece la abertura por los dos lados:

```python
paso, pad = 0.8, 0.55          # TQFP-32_7x7mm_P0.8mm de la biblioteca de KiCad 10
puentes = [round(paso - pad - 2 * expansion, 3) for expansion in (0.0, 0.05)]
print(puentes)  # => [0.25, 0.15]
```

Con la abertura igual al pad quedan 0,25 mm de puente; con 0,05 mm de expansión, 0,15 mm. Las dos superan los 0,10 mm del verde y los 0,13 mm del negro, así que cualquiera de los dos colores vale, aunque con el negro el margen es pequeño. Con un TQFP de 0,5 mm de paso (pads de 0,3 mm), los 0,05 mm de expansión dejarían 0,10 mm: justo el mínimo en verde e imposible en negro. Si el puente desaparece, entre los pads queda cobre al aire y la soldadura en pasta forma puentes con mucha más facilidad (capítulo 23). En KiCad, la regla `solder_mask_bridge` y el valor del fabricante en las reglas lo avisan antes de pedir.
</details>
