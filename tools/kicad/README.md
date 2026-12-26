# Diseños de KiCad de los libros

Las placas de *Diseño de placas* (`books/pcb/`) son proyectos de KiCad 10 **generados desde Python**, como las figuras: el esquema, la placa y el proyecto salen de un `build.py`, un comprobador los genera de nuevo, les pasa el ERC y el DRC y exporta los ficheros de fabricación, y los ficheros generados se versionan para que el lector los abra en KiCad. Esta guía explica cómo se escribe un diseño, la API y cómo se comprueba.

## Un diseño

Cada diseño vive en `books/<libro>/designs/<id>/`:

- `build.py`: la fuente. Define `build(out: pathlib.Path) -> None`, que escribe en `out` el esquema, la placa y el proyecto.
- `<id>.kicad_pro`, `<id>.kicad_sch`, `<id>.kicad_pcb`, `sym-lib-table` y `fp-lib-table`: lo generado (se versiona).

`<id>` va en inglés, en minúsculas y con guiones (`led-demo`, `buck-board`), y es también el nombre del proyecto. El ejemplo completo y comprobado es `books/pcb/designs/led-demo/build.py`:

```python
from pathlib import Path

from kicad.board import Board
from kicad.schematic import Schematic

NAME = "led-demo"
G = 1.27  # rejilla del esquema


def build(out: Path) -> None:
    sch = Schematic(NAME, title="LED de demostración")
    r1 = sch.symbol("Device:R", "R1", "470", (40 * G, 36 * G),
                    footprint="Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal")
    d1 = sch.symbol("Device:LED", "D1", "rojo", (40 * G, 45 * G), rotation=90,
                    footprint="LED_THT:LED_D5.0mm")
    sch.wire(sch.power("power:+5V", (40 * G, 30 * G)), r1.pin("1"))
    sch.wire(r1.pin("2"), d1.pin("A"))
    ...
    sch.write(out)

    pcb = Board(out, NAME)                  # lee la netlist del esquema recién escrito
    pcb.outline_rect(100, 100, 30, 20)
    pcb.place("R1", (109, 108.73))
    pcb.place("D1", (124, 108.73), rotation=180)
    pcb.connect(("R1", "2"), ("D1", "2"))   # pista entre dos pads de la misma red
    pcb.zone("GND", "B.Cu")                 # plano de masa en toda la cara inferior
    pcb.save()
```

Ejecuta `build.py` el comprobador (ver más abajo), no tú: necesita el módulo `pcbnew` de KiCad, que solo existe en el Python del sistema (en la máquina del autor, `/usr/bin/python3.14`), y `tools/` en el `sys.path`.

## El esquema: `kicad.schematic`

`Schematic(nombre, title="", paper="A4")` escribe un `.kicad_sch` a mano, sin KiCad: copia los símbolos de las bibliotecas oficiales (`/usr/share/kicad/symbols`, o `KICAD_SHARE_DIR`) a su `lib_symbols` y calcula dónde cae cada pin.

| Método | Qué hace |
|---|---|
| `symbol(lib_id, ref, valor, (x, y), footprint=…, rotation=0, unit=1)` | Coloca un símbolo («Device:R», «MCU_Microchip_ATmega:ATmega328P-A»…). Devuelve un `PlacedSymbol`: `.pin("2")` o `.pin("A")` da el extremo del pin, por número o por nombre. |
| `power(lib_id, (x, y), rotation=0)` | Símbolo de alimentación («power:GND», «power:+5V», «power:PWR_FLAG»), con referencia `#PWRnn`/`#FLGnn`. Devuelve su pin. |
| `wire(p1, p2, …)` | Cable por esos puntos, tramo a tramo. |
| `label(nombre, (x, y))` | Etiqueta de red local: todo lo que toca queda en la red `/nombre`. |
| `junction(p)`, `no_connect(p)`, `text(texto, p)` | Unión, marca de pin sin conectar a propósito y nota. |
| `write(carpeta)` | Escribe `<nombre>.kicad_sch`, un `.kicad_pro` mínimo y las dos tablas de bibliotecas. |

- Coordenadas en milímetros, con Y hacia abajo. El origen del símbolo va en la **rejilla de 1,27 mm** (`symbol` da error si no): así los pines, que en las bibliotecas están en la de 2,54 mm, caen en la rejilla y el ERC no avisa de extremos sueltos.
- `rotation` admite 0, 90, 180 y 270 (en sentido antihorario, como la tecla R de KiCad). No hay espejo.
- Un cable o una etiqueta solo conectan si **acaban** justo en el extremo de un pin o de otro cable; un pin que cae en mitad de un cable no se une. Parte los cables en esos puntos (`wire(a, punto, b)`).
- Una red que solo tiene pines pasivos y un símbolo de alimentación necesita un `PWR_FLAG` (si no, el ERC da «Input Power pin not driven»): ponlo donde entra la alimentación, en el conector.
- Las tablas apuntan a las bibliotecas con las variables de KiCad (`${KICAD10_SYMBOL_DIR}/Device.kicad_sym`), así el proyecto se abre igual en Windows o macOS.

## La placa: `kicad.board`

`Board(carpeta, nombre, rules=Rules())` crea la placa con `pcbnew`. Lee la netlist del esquema (`kicad-cli sch export netlist`), así que **las huellas y las redes salen del esquema**: no hay que repetirlas. Coordenadas en milímetros, Y hacia abajo, como en el editor de placas; conviene dibujar la placa dentro de la hoja A4 (de (100, 100) en adelante, por ejemplo).

| Método | Qué hace |
|---|---|
| `place(ref, (x, y), rotation=0, back=False)` | Pone la huella del campo `Footprint` del símbolo, con su referencia, valor, campos y redes. |
| `pad(ref, "1")`, `net_of(ref, "1")` | Centro del pad y nombre de su red. |
| `connect((ref, pad), (ref, pad), through=[…], width=None, layer="F.Cu")` | Pista entre dos pads, pasando por los puntos `through`. Da error si los pads no están en la misma red. |
| `track([p1, p2, …], net=…, width=None, layer="F.Cu")` | Pista libre por esos puntos. |
| `via((x, y), net=…)` | Vía pasante con el diámetro y el taladro de las reglas. |
| `outline([…])`, `outline_rect(x, y, ancho, alto)` | Contorno de la placa (Edge.Cuts). |
| `zone(red, capa, esquinas=None, clearance=None, min_width=0.25, priority=0)` | Zona de cobre rellena con alivios térmicos; sin esquinas, ocupa todo el contorno. |
| `text(texto, (x, y), layer="F.Silkscreen", size=1.0)` | Texto en la serigrafía. |
| `footprint(ref)` | El objeto `FOOTPRINT` de `pcbnew`, para lo que la API no cubra. |
| `save()` | Comprueba que están todas las huellas, rellena las zonas y guarda la placa y el proyecto con las reglas. |

`Rules` (en `kicad.rules`) lleva las reglas que comprueba el DRC, en milímetros: ancho de pista por defecto (0,5) y mínimo (0,25), separación (0,25), vía (0,8 con taladro de 0,4), taladro mínimo (0,3), anillo mínimo (0,15), separación al borde (0,5) y número de capas (2). Son prudentes para un fabricante de prototipos barato; un diseño que necesite otras las pasa: `Board(out, NAME, Rules(clearance=0.2, copper_layers=4))`.

Los nombres de capa son los de KiCad 10: `F.Cu`, `B.Cu`, `In1.Cu`…, `F.Silkscreen`, `Edge.Cuts`.

## Comprobar

```bash
/usr/bin/python3.14 tools/check_designs_kicad.py books/pcb            # genera y copia a cada diseño
/usr/bin/python3.14 tools/check_designs_kicad.py --check books/pcb    # ¿está al día lo versionado?
/usr/bin/python3.14 tools/check_designs_kicad.py books/pcb/designs/led-demo   # uno solo
```

El comprobador puede ejecutarse con cualquier Python (también `.venv/bin/python`): genera cada diseño en otro proceso con un intérprete que tenga `pcbnew` (el suyo si lo tiene; si no, `--python`, `KICAD_PYTHON` o el primer `python3.X` del PATH que lo tenga). Por cada diseño, en un directorio temporal:

1. **ERC** (`kicad-cli sch erc`): ningún error ni aviso. Si un aviso es correcto en ese diseño, se admite en su `build.py` con su motivo, y sale en el informe marcado como «(admitido)»:

   ```python
   ERC_ADMITTED = {"pin_to_pin": "la salida del regulador va a un pin sin tipo de la hoja de datos"}
   ```

   Hoy no hay ninguno admitido: los avisos que da un esquema generado con esta API (pines sin conectar, etiquetas sueltas, alimentación sin `PWR_FLAG`, símbolos distintos de la biblioteca) son siempre errores del diseño.
2. **DRC** con `--schematic-parity`: ninguna infracción (ni errores ni avisos), ningún elemento sin conectar y ninguna diferencia entre la placa y el esquema. Aquí no se admite nada.
3. **Fabricación**: exporta los Gerber y los taladros (`kicad-cli pcb export gerbers` y `drill`); tiene que salir sin errores y con las capas de cobre, el contorno y el fichero `.drl`.
4. Sin `--check`, copia lo generado a la carpeta del diseño; con `--check`, falla si lo versionado no coincide byte a byte.

Termina con código 1 si algún diseño falla, y lista cada infracción con su tipo, su descripción y la posición de los elementos en milímetros. El CI (job `electronics`, sobre Arch Linux con el paquete `kicad`) ejecuta el `--check`.

## Determinismo

Generar dos veces tiene que dar los mismos bytes, o el `--check` no serviría:

- **Esquema**: los UUID salen de `uuid5` a partir del nombre del proyecto y de lo que identifica cada elemento (la referencia de un símbolo, la red y la posición de una etiqueta…), y no se escriben fechas.
- **Placa**: antes de crearla, `Board` siembra el generador de UUID de KiCad con el nombre del proyecto (`pcbnew.KIID.SeedGenerator`); como las huellas, pistas y zonas se crean siempre en el mismo orden, salen los mismos UUID.
- **Proyecto**: lo reescribe `pcbnew` al guardar la placa (con las reglas de diseño); después se le pone a la hoja raíz el UUID del esquema, que `pcbnew` no conoce.

Lo generado depende de la versión de KiCad y de sus bibliotecas (los símbolos y las huellas se copian dentro de los ficheros): tras actualizar KiCad o `kicad-library`, regenera todos los diseños y revisa el diff antes de versionarlo.

## Figuras de placas

Las vistas de una placa en los capítulos son figuras SVG normales (ver `tools/figures/README.md`), dibujadas por `figures.kicad_view` a partir del `.kicad_pcb` versionado. No necesita KiCad, así que `tools/figures/build.py` sigue funcionando con `.venv`:

```python
"""Capítulo 3: la placa del diseño de ejemplo led-demo."""

from pathlib import Path

from figures import kicad_view

BOARD = Path(__file__).resolve().parents[2] / "designs" / "led-demo" / "led-demo.kicad_pcb"


def draw() -> str:
    return kicad_view.board_figure(BOARD, kicad_view.View(scale=18))
```

`View` elige las capas de cobre (de abajo arriba; por defecto `("B.Cu", "F.Cu")`, la inferior en azul claro y la superior en amarillo), si se dibuja la serigrafía, la escala en píxeles por milímetro y el margen. Para anotar encima de la placa, usa `kicad_view.load` y `kicad_view.draw` sobre tu propio `svg.Canvas`, con un `Frame` que pasa de milímetros a píxeles. Las pistas en arco, los pads de forma libre y el texto girado se simplifican (ver la cabecera del módulo). Al cambiar un diseño, regenera primero el diseño y luego las figuras.

Se descartó `kicad-cli pcb export svg`: escribe colores fijos (`fill:#C83434`) en estilos en línea, todas las capas en un mismo color por capa sin distinguir lo que importa en la figura, y atributos que la lista blanca de `src/lib/markdown/svg-allowlist.ts` no admite (`xmlns:svg`); habría que traducirlo entero y, además, necesita KiCad para regenerar las figuras.

## Ficheros

| Fichero | Qué hay |
|---|---|
| `sexpr.py` | Leer, recorrer y volcar S-expressions (el formato de todos los ficheros de KiCad). |
| `paths.py` | Dónde están las bibliotecas y las tablas `sym-lib-table`/`fp-lib-table`. |
| `symbols.py` | Símbolos de biblioteca: `extends` resuelto, pines por unidad y su posición en el esquema. |
| `schematic.py` | La API del esquema. |
| `project.py` | El `.kicad_pro`. |
| `cli.py` | Llamadas a `kicad-cli` (con `LANG=C`) y lectura de la netlist. |
| `rules.py`, `footprints.py`, `board.py` | La API de la placa (las dos últimas necesitan `pcbnew`). |
| `checks.py` | ERC, DRC, fabricación y comparación con lo versionado, para el comprobador. |
