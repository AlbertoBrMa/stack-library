"""Capítulo 1: los pasos de fabricación de una placa de dos caras y la regla de cada uno."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN

STEPS = (
    ("Panel de FR-4 con cobre", ""),
    ("Taladrado", "taladro mínimo"),
    ("Metalizado de los agujeros", "relación de aspecto, anillo mínimo"),
    ("Imagen de las pistas", "ancho y separación mínimos"),
    ("Grabado del cobre", "ancho y separación mínimos"),
    ("Máscara de soldadura", "margen de la máscara, puente mínimo"),
    ("Acabado de las almohadillas", "el que elijas: HASL, ENIG, OSP…"),
    ("Serigrafía", "alto y grosor mínimos del texto"),
    ("Contorno (fresado o en V)", "separación del cobre al borde"),
    ("Prueba eléctrica", "lista de redes"),
)
X, W, H, GAP, TOP = 20, 240, 30, 12, 40


def draw() -> str:
    d = BlockDiagram(640, TOP + len(STEPS) * (H + GAP) + 10)
    d.label(X + W / 2, 18, "Paso de fabricación", anchor="middle", weight="600", size=14)
    d.label(X + W + 40, 18, "Regla de diseño que nace de él", anchor="start", weight="600",
            size=14)
    previous = None
    for k, (step, rule) in enumerate(STEPS):
        y = TOP + k * (H + GAP)
        box = d.box(X, y, W, H, step, tone=ACCENT if rule else PLAIN)
        if previous is not None:
            d.arrow(previous.bottom(), box.top())
        if rule:
            d.line(box.right(), (X + W + 30, y + H / 2))
            d.label(X + W + 40, y + H / 2, rule, anchor="start")
        previous = box
    return d.svg()
