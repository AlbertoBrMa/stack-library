"""Capítulo 8: la cadena de protecciones de una entrada de 12 V y quién recoge el fallo de quién."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, MUTED, PLAIN, WARM, YEL

Y = 70
H = 62
W = 112
GAP = 22


def draw() -> str:
    d = BlockDiagram(660, 330)
    x0 = 10
    conn = d.box(x0, Y, 70, H, "Entrada", ["12 V"], tone=MUTED)
    fuse = d.box(conn.x + 70 + GAP, Y, W, H, "F1", ["fusible o PTC"], tone=ACCENT)
    pmos = d.box(fuse.x + W + GAP, Y, W, H, "Q1", ["MOSFET P"], tone=ACCENT)
    limit = d.box(pmos.x + W + GAP + 30, Y, W, H, "Limitador", ["eFuse o transistor"], tone=ACCENT)
    load = d.box(limit.x + W + GAP, 10 + Y - 10, 660 - limit.x - W - GAP - 10, H, "Circuito",
                 tone=PLAIN)
    for a, b in ((conn, fuse), (fuse, pmos), (pmos, limit), (limit, load)):
        d.arrow(a.right(), b.left())
    node_x = pmos.x + W + GAP / 2 + 15
    d.line((node_x, Y + H / 2), (node_x, 175))
    tvs = d.box(node_x - 56, 175, W, 50, "TVS", ["a masa"], tone=WARM)
    d.line(tvs.bottom(), (tvs.bottom()[0], 250))
    d.line((10, 250), (650, 250), color=MUTE)
    d.label(14, 264, "masa", anchor="start")
    notes = [
        (fuse, "cortocircuito", "sobrecarga larga"),
        (pmos, "polaridad", "invertida"),
        (limit, "carga que pide", "demasiado"),
    ]
    for box, first, second in notes:
        d.label(box.center[0], Y - 34, first)
        d.label(box.center[0], Y - 18, second)
    d.label(tvs.center[0] + 70, 190, "picos cortos", anchor="start")
    d.label(tvs.center[0] + 70, 206, "de sobretensión", anchor="start")
    d.arrow((tvs.x, tvs.center[1]), (fuse.center[0], tvs.center[1]), fuse.bottom(), color=YEL,
            dashed=True)
    first = "discontinua: si la TVS muere en corto (sobretensión mantenida),"
    d.label(14, 290, first, anchor="start", color=YEL)
    d.label(14, 308, "la corriente sube y abre F1: el fallo de una lo recoge otra",
            anchor="start", color=YEL)
    return d.svg()
