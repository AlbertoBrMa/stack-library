"""Capítulo 27: las etapas del programa que escribe la memoria técnica de la vivienda."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTED, PLAIN, WARM

W, BOX_H, GAP = 520.0, 44.0, 22.0
X0 = 60.0
STAGES = (
    ("1. suministro", "previsión con el coche entero, IGA y fusibles de la CPM", PLAIN),
    ("2. derivación individual", "sección por caída y cortocircuito en el cuadro", PLAIN),
    ("3. circuitos", "calentamiento, caída, magnético, I²t y poder de corte", PLAIN),
    ("4. diferenciales", "repartir las fugas: 9 mA por diferencial de 30 mA", WARM),
    ("5. tierra y verificaciones", "RA · Ia ≤ UL y lo que debería medir la instaladora", PLAIN),
)


def draw() -> str:
    d = BlockDiagram(640, 20 + (len(STAGES) + 2) * (BOX_H + GAP))
    box = d.box(X0, 20, W, BOX_H, "datos de la vivienda",
                ["cargas, circuitos, red, tierra, fugas, FV y recarga"], tone=MUTED)
    for title, detail, tone in STAGES:
        y = box.y + BOX_H + GAP
        d.arrow(box.bottom(), (box.bottom()[0], y))
        box = d.box(X0, y, W, BOX_H, title, [detail], tone=tone)
    y = box.y + BOX_H + GAP
    d.arrow(box.bottom(), (box.bottom()[0], y))
    d.box(X0, y, W, BOX_H, "6. memoria", ["un diccionario con cada decisión y su número"],
          tone=ACCENT)
    return d.svg()
