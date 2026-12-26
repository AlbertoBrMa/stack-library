"""Capítulo 6: las dos caras de cobre de la placa regulated-supply, leídas de su .kicad_pcb.

Arriba, la cara superior (F.Cu): las pistas de entrada y de salida y el plano de masa que las
rodea. Abajo, la cara inferior (B.Cu): un plano de masa entero, sin pistas. Los pads son todos
pasantes y están en las dos caras; los de masa se unen a los planos con alivios térmicos.
"""

from pathlib import Path

from figures import kicad_view
from figures.style import BLUE, MUTE
from figures.svg import Canvas, TextStyle

BOARD = (Path(__file__).resolve().parents[2] / "designs" / "regulated-supply"
         / "regulated-supply.kicad_pcb")
SCALE = 9.0
MARGIN = 12.0
TITLE = 26.0


def draw() -> str:
    board = kicad_view.load(BOARD)
    x0, y0, x1, y1 = kicad_view.outline_box(board)
    width, height = (x1 - x0) * SCALE + 2 * MARGIN, (y1 - y0) * SCALE + 2 * MARGIN
    c = Canvas(width, 2 * (height + TITLE))
    style = TextStyle(anchor="start", color=MUTE)
    panels = (
        ("F.Cu, cara superior (vista desde arriba)", kicad_view.View(layers=("F.Cu",)), 0.0),
        ("B.Cu, cara inferior (vista desde arriba, a través de la placa)",
         kicad_view.View(layers=("B.Cu",), colors={"B.Cu": BLUE}, silk=False), height + TITLE),
    )
    for title, view, offset in panels:
        c.text(MARGIN, offset + TITLE / 2, title, style)
        top = y0 - (offset + TITLE) / SCALE
        kicad_view.draw(c, board, kicad_view.Frame(x0, top, SCALE, MARGIN), view)
    return c.render()
