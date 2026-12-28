"""Capítulo 9: estructura de la calculadora de líneas."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

W, H = 180.0, 78.0


def draw() -> str:
    d = BlockDiagram(640, 440)
    data = d.box(20, 20, 600, 70, "datos", ["tabla A, resistividades, R20,",
                                             "bucle hasta el cuadro, clase 3"], tone=PLAIN)
    xs = (20.0, 230.0, 440.0)
    titles = (("iz", ["calentamiento:", "tabla A y factores"]),
              ("caida_pct", ["caída de tensión:", "monofásica y trifásica"]),
              ("icc_extremos", ["cortocircuito_ok:", "Icc mín > Im, I²t ≤ k²S²"]))
    boxes = []
    for x, (title, lines) in zip(xs, titles, strict=True):
        box = d.box(x, 150, W, H, title, lines, tone=ACCENT, mono=False)
        d.arrow(data.bottom((x + W / 2 - data.x) / data.w), box.top())
        boxes.append(box)
    choose = d.box(20, 290, 600, 60, "elegir_seccion", ["la primera sección que cumple",
                                                        "y el criterio que la decide"], tone=WARM)
    for box in boxes:
        d.arrow(box.bottom(), choose.top((box.x + W / 2 - choose.x) / choose.w))
    report = d.box(230, 380, 180, 50, "informe", ["los diez circuitos"], tone=PLAIN)
    d.arrow(choose.bottom(), report.top())
    return d.svg()
