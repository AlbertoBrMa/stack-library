"""Capítulo 15: qué hay dentro de un cargador USB de red (solo para entenderlo; no se abre)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, PLAIN, WARM

BARRIER = 362


def draw() -> str:
    d = BlockDiagram(680, 490)
    d.group(8, 8, BARRIER - 20, 454, "Primario: tensión de red", tone=WARM)
    d.group(BARRIER + 12, 8, 680 - BARRIER - 20, 454, "Secundario: baja tensión", tone=ACCENT)
    red = d.box(24, 50, 130, 50, "Red 230 V", ["enchufe"], tone=PLAIN)
    filt = d.box(190, 50, 140, 50, "Fusible y filtro", ["contra interferencias"])
    rect = d.box(190, 130, 140, 50, "Puente", ["rectificador"])
    bulk = d.box(190, 210, 140, 56, "Condensador", ["unos 325 V continuos"])
    ctrl = d.box(24, 300, 150, 56, "Controlador", ["y MOSFET de", "alta tensión"])
    trafo = d.box(
        BARRIER - 70, 300, 140, 56, "Transformador", ["energía, sin conexión"], tone=PLAIN
    )
    sec = d.box(BARRIER + 104, 300, 100, 56, "Rectificador", ["(síncrono)"])
    out = d.box(BARRIER + 224, 300, 84, 56, "Salida", ["USB-C"])
    tl = d.box(BARRIER + 104, 390, 100, 56, "TL431", ["compara Vsal"])
    pd = d.box(BARRIER + 224, 390, 84, 56, "USB PD", ["5\N{EN DASH}20 V"])
    opto = d.box(BARRIER - 70, 390, 140, 56, "Optoacoplador", ["luz, sin conexión"], tone=PLAIN)
    d.arrow(red.right(), filt.left())
    d.arrow(filt.bottom(), rect.top())
    d.arrow(rect.bottom(), bulk.top())
    d.arrow(bulk.bottom(), (bulk.bottom()[0], 282), (ctrl.top()[0], 282), ctrl.top())
    d.arrow(ctrl.right(), trafo.left())
    d.arrow(trafo.right(), sec.left())
    d.arrow(sec.right(), out.left())
    d.arrow(out.bottom(0.3), (out.bottom(0.3)[0], 372), (tl.top()[0], 372), tl.top())
    d.arrow(pd.left(), tl.right())
    d.arrow(tl.left(), opto.right())
    d.arrow(opto.left(), (ctrl.bottom()[0], opto.left()[1]), ctrl.bottom())
    d.line((BARRIER, 8), (BARRIER, 296), color=MUTE)
    d.line((BARRIER, 360), (BARRIER, 386), color=MUTE)
    d.line((BARRIER, 450), (BARRIER, 470), color=MUTE)
    d.label(BARRIER, 480, "barrera de aislamiento")
    return d.svg()
