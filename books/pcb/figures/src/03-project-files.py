"""Capítulo 3: los ficheros de un proyecto de KiCad y de dónde sale cada cosa."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, MUTED, PLAIN, WARM

W, H = 180, 74
X_SCH, X_PCB, X_PRO = 22, 262, 482


def draw() -> str:
    d = BlockDiagram(680, 470)
    d.group(10, 8, 452, 104, "Bibliotecas de la instalación", tone=MUTED)
    sym = d.box(X_SCH, 44, W, 54, "Símbolos", ["Device.kicad_sym…"])
    fp = d.box(X_PCB, 44, W, 54, "Huellas", ["LED_THT.pretty/…"])
    sym_t = d.box(X_SCH + 25, 136, W - 50, 36, "sym-lib-table", mono=True)
    fp_t = d.box(X_PCB + 25, 136, W - 50, 36, "fp-lib-table", mono=True)
    d.group(10, 196, 660, 150, "Carpeta del proyecto", tone=PLAIN)
    sch = d.box(X_SCH, 240, W, H + 20, ".kicad_sch",
                ["símbolos (copiados),", "cables, etiquetas", "ERC"], tone=ACCENT, mono=True)
    pcb = d.box(X_PCB, 240, W, H + 20, ".kicad_pcb",
                ["huellas (copiadas), pistas,", "zonas ya rellenas", "DRC"], tone=ACCENT,
                mono=True)
    pro = d.box(X_PRO, 240, W, H + 20, ".kicad_pro",
                ["JSON: reglas del DRC,", "clases de red, ajustes"], tone=WARM, mono=True)
    fab = d.box(X_PCB, 384, W, 64, "Fabricación", ["Gerber, taladros, BOM"], tone=WARM)
    d.arrow(sym.bottom(), sym_t.top())
    d.arrow(fp.bottom(), fp_t.top())
    d.arrow(sym_t.bottom(), sch.top())
    d.arrow(fp_t.bottom(), pcb.top())
    d.arrow(sch.right(0.4), pcb.left(0.4))
    d.label((X_SCH + W + X_PCB) / 2, 262, "netlist", color=MUTE)
    d.arrow(pro.left(0.6), pcb.right(0.6), dashed=True, color=MUTE)
    d.arrow(pcb.bottom(), fab.top())
    d.label(X_PCB + W + 12, 366, "kicad-cli pcb export…", anchor="start", mono=True)
    d.label(X_PRO + W / 2, 140, "las tablas apuntan a las", color=MUTE)
    d.label(X_PRO + W / 2, 156, "bibliotecas con variables:", color=MUTE)
    d.label(X_PRO + W / 2, 174, "${KICAD10_FOOTPRINT_DIR}", mono=True)
    return d.svg()
