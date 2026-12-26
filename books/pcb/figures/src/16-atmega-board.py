"""Capítulo 16: las dos caras de señal de la placa atmega-board, leídas de su .kicad_pcb.

Arriba, L1 (F.Cu) con la serigrafía; abajo, L4 (B.Cu), con las pocas pistas lentas que bajan a
esa cara. Los planos de L2 (masa) y L3 (+5 V) ocupan toda la placa y no se dibujan.
"""

from pathlib import Path

from figures import kicad_view
from figures.style import BLUE, MUTE
from figures.svg import Canvas, TextStyle

BOARD = Path(__file__).resolve().parents[2] / "designs" / "atmega-board" / "atmega-board.kicad_pcb"
SCALE = 10.5
MARGIN = 12.0
TITLE = 26.0


def draw() -> str:
    board = kicad_view.load(BOARD)
    x0, y0, x1, y1 = kicad_view.outline_box(board)
    width, height = (x1 - x0) * SCALE + 2 * MARGIN, (y1 - y0) * SCALE + 2 * MARGIN
    c = Canvas(width, 2 * (height + TITLE))
    style = TextStyle(anchor="start", color=MUTE)
    panels = (
        ("L1 (F.Cu), cara de los componentes", kicad_view.View(layers=("F.Cu",)), 0.0),
        ("L4 (B.Cu), cara inferior", kicad_view.View(layers=("B.Cu",), colors={"B.Cu": BLUE},
                                                     silk=False), height + TITLE),
    )
    for title, view, offset in panels:
        c.text(MARGIN, offset + TITLE / 2, title, style)
        top = y0 - (offset + TITLE) / SCALE
        kicad_view.draw(c, board, kicad_view.Frame(x0, top, SCALE, MARGIN), view)
    return c.render()
