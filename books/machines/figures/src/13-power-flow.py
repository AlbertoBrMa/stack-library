"""Capítulo 13: flujo de potencia del motor de referencia en su punto nominal."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

W, H, GAP, TOP = 130, 56, 40, 30
STAGES = [("entrada", "4586 W"), ("entrehierro", "4347 W"), ("mecánica interna", "4194 W"),
          ("útil, en el eje", "4134 W")]
LOSSES = [("cobre estátor", "239 W"), ("cobre rotor", "152 W  (s·Pag)"), ("mecánicas", "60 W")]


def draw() -> str:
    d = BlockDiagram(4 * W + 3 * GAP + 20, 230)
    boxes = []
    for k, (title, value) in enumerate(STAGES):
        tone = ACCENT if k in {0, 3} else PLAIN
        boxes.append(d.box(10 + k * (W + GAP), TOP, W, H, title, [value], tone=tone))
    for k, (title, value) in enumerate(LOSSES):
        left, right = boxes[k], boxes[k + 1]
        d.arrow(left.right(), right.left())
        x_mid = (left.right()[0] + right.left()[0]) / 2
        loss = d.box(x_mid - W / 2, TOP + H + 60, W, H, title, [value], tone=WARM)
        d.arrow((x_mid, TOP + H / 2), loss.top())
    return d.svg()
