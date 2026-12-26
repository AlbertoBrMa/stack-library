"""Capítulo 21: el paquete de fabricación, de dónde sale cada fichero y quién lo usa."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTED, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(660, 400)
    d.group(10, 10, 150, 340, "KiCad", tone=MUTED)
    pcb = d.box(24, 54, 122, 60, "Placa", [".kicad_pcb"])
    sch = d.box(24, 270, 122, 60, "Esquema", [".kicad_sch"])
    bare = d.box(220, 20, 220, 150, "Placa desnuda", [
        "Gerber de cobre", "Gerber de máscara", "Gerber de serigrafía",
        "Gerber del contorno", "taladros (Excellon)", "fichero de trabajo (.gbrjob)"],
        tone=ACCENT)
    asm = d.box(220, 250, 220, 110, "Montaje", [
        "Gerber de pasta (plantilla)", "posiciones (.csv)", "lista de materiales (BOM)"],
        tone=WARM)
    fab = d.box(500, 65, 148, 60, "Fabricante", ["de placas"], tone=PLAIN)
    mnt = d.box(500, 275, 148, 60, "Montador", ["pone los componentes"], tone=PLAIN)
    y_bare = pcb.right(0.4)[1]
    d.arrow(pcb.right(0.4), (bare.x, y_bare))
    d.arrow(pcb.right(0.75), (195, pcb.right(0.75)[1]), (195, asm.left(0.3)[1]), asm.left(0.3))
    d.arrow(sch.right(), (asm.x, sch.right()[1]))
    d.label(206, 205, "kicad-cli pcb export gerbers | drill | pos", mono=True, anchor="start")
    d.label(330, 378, "kicad-cli sch export bom", mono=True)
    d.arrow(bare.right(0.5), fab.left())
    d.arrow(asm.right(0.5), mnt.left())
    d.arrow(fab.bottom(), mnt.top())
    d.label(566, 200, "placas desnudas", anchor="end")
    return d.svg()
