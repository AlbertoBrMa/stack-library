"""Capítulo 13: la caída de tensión en un raíl con un cortocircuito en el nudo E."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, MUTED, WARM

W, H = 112.0, 50.0
# nudo: (x, y, título, detalle, caída en mV, tono)
NODES = {
    "U2": (10, 110, "U2", "inyección 0,5 A", "0 mV", ACCENT),
    "A": (180, 110, "A", "unión", "14,7 mV", ACCENT),
    "B": (180, 230, "B", "C1", "14,7 mV", MUTED),
    "C": (350, 110, "C", "unión", "24,6 mV", ACCENT),
    "D": (350, 230, "D", "micro", "24,6 mV", MUTED),
    "E": (520, 110, "E", "MLCC en corto", "34,4 mV", WARM),
}
# (desde, hasta, rótulo de la pista, lleva corriente)
POR = "\N{MULTIPLICATION SIGN}"
EDGES = [("U2", "A", f"30 {POR} 0,5 mm", True), ("A", "B", f"15 {POR} 0,3 mm", False),
         ("A", "C", f"20 {POR} 0,5 mm", True), ("C", "D", f"10 {POR} 0,3 mm", False),
         ("C", "E", f"12 {POR} 0,3 mm", True)]


def draw() -> str:
    d = BlockDiagram(645, 310)
    boxes = {}
    for key, (x, y, title, detail, drop, tone) in NODES.items():
        boxes[key] = d.box(x, y, W, H, title, [detail], tone=tone)
        below = tone == MUTED
        d.label(x + W / 2, y + H + 14 if below else y - 12, drop,
                color=MUTE if below else BLUE, size=14, weight="700")
    for a, b, text, current in EDGES:
        ba, bb = boxes[a], boxes[b]
        color = BLUE if current else MUTE
        if ba.y == bb.y:
            d.line(ba.right(), bb.left(), color=color, width=3 if current else 1.5)
            d.label((ba.right()[0] + bb.left()[0]) / 2, ba.y + H + 12, text)
        else:
            d.line(ba.bottom(), bb.top(), color=color)
            d.label(ba.x + W / 2 + 8, (ba.y + H + bb.y) / 2, text, anchor="start")
    d.label(10, 20, "Caída respecto a U2, medida con la punta negra en U2:", anchor="start",
            size=14, color=MUTE)
    d.label(10, 44, "solo crece hacia el corto; una rama sin corriente queda a la tensión de su",
            anchor="start")
    d.label(10, 62, "unión (B y D, en gris).", anchor="start")
    return d.svg()
