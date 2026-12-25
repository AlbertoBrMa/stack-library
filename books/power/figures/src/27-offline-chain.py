"""Capítulo 27: de la clavija a la salida de baja tensión en una fuente de red."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, PLAIN, WARM

BARRIER = 238


def draw() -> str:
    d = BlockDiagram(680, 400)
    plug = d.box(10, 30, 120, 62, "Clavija", ["fase, neutro", "y tierra (clase I)"], tone=WARM)
    fuse = d.box(145, 30, 120, 62, "Fusible", ["y varistor"], tone=WARM)
    emi = d.box(280, 30, 120, 62, "Filtro EMI", ["bobina de modo", "común, X e Y"], tone=WARM)
    ntc = d.box(415, 30, 115, 62, "NTC", ["pico de arranque"], tone=WARM)
    bridge = d.box(545, 30, 125, 62, "Puente", ["de diodos"], tone=WARM)
    pfc = d.box(545, 126, 125, 66, "PFC (boost)", ["solo si > 75 W;", "unos 400 V"], tone=WARM)
    bulk = d.box(415, 126, 115, 66, "Condensador", ["de entrada"], tone=WARM)
    conv = d.box(
        210,
        126,
        180,
        66,
        "Convertidor aislado",
        ["flyback o resonante,", "con su controlador"],
        tone=WARM,
    )
    trafo = d.box(230, 210, 140, 56, "Transformador", ["cruza la barrera"], tone=PLAIN)
    opto = d.box(430, 210, 140, 56, "Optoacoplador", ["cruza la barrera"], tone=PLAIN)
    rect = d.box(210, 300, 180, 62, "Rectificador", ["y condensador de salida"], tone=ACCENT)
    out = d.box(40, 300, 130, 62, "Salida", ["baja tensión"], tone=ACCENT)
    ctrl = d.box(430, 300, 140, 62, "Control", ["mide la salida"], tone=ACCENT)
    d.arrow(plug.right(), fuse.left())
    d.arrow(fuse.right(), emi.left())
    d.arrow(emi.right(), ntc.left())
    d.arrow(ntc.right(), bridge.left())
    d.arrow(bridge.bottom(), pfc.top())
    d.arrow(pfc.left(), bulk.right())
    d.arrow(bulk.left(), conv.right())
    d.arrow(conv.bottom(), trafo.top())
    d.arrow(trafo.bottom(), rect.top())
    d.arrow(rect.left(), out.right())
    d.arrow(rect.right(), ctrl.left())
    d.arrow(ctrl.top(), opto.bottom())
    corner = (conv.bottom(0.97)[0], opto.left(0.3)[1])
    d.arrow(opto.left(0.3), corner, conv.bottom(0.97))
    for x1, x2 in ((8, 222), (378, 422), (578, 672)):
        d.canvas.line([(x1, BARRIER), (x2, BARRIER)], color=MUTE, dashed=True)
    d.label(100, BARRIER - 12, "primario (red)")
    d.label(100, BARRIER + 14, "secundario (baja tensión)")
    d.label(625, BARRIER - 12, "barrera de")
    d.label(625, BARRIER + 14, "aislamiento")
    return d.svg()
