"""Capítulo 16: detalle de la placa atmega-board, del USB-C al oscilador, leído de su .kicad_pcb."""

from pathlib import Path

from figures import kicad_view
from figures.style import BLUE, BLUE_BG, INK, YEL
from figures.svg import Canvas, TextStyle

BOARD = Path(__file__).resolve().parents[2] / "designs" / "atmega-board" / "atmega-board.kicad_pcb"
LEFT, TOP, RIGHT, BOTTOM = 101.0, 106.5, 133.5, 128.5  # ventana en mm
SCALE = 20.0
MARGIN = 10.0
# Notas: texto, posición del texto (mm) y punto al que señala (mm).
NOTES = [
    ("B6 se une a A6 por detrás de los pads", (101.5, 107.4), (106.9, 118.6)),
    ("B7 baja a L4 y vuelve junto al CH340C", (101.5, 127.6), (111.6, 120.2)),
    ("isla del oscilador", (114.0, 126.2), (124.8, 123.4)),
]


def draw() -> str:
    board = kicad_view.load(BOARD)
    c = Canvas((RIGHT - LEFT) * SCALE + 2 * MARGIN, (BOTTOM - TOP) * SCALE + 2 * MARGIN)
    frame = kicad_view.Frame(LEFT, TOP, SCALE, MARGIN)
    view = kicad_view.View(layers=("B.Cu", "F.Cu"), colors={"B.Cu": BLUE_BG, "F.Cu": YEL})
    kicad_view.draw(c, board, frame, view)
    style = TextStyle(anchor="start", color=BLUE)
    for text, at, target in NOTES:
        tx, ty = frame.p(*at)
        c.backdrop(tx - 4, ty - 10, len(text) * 7.6 + 8, 20, radius=4)
        c.text(tx, ty, text, style)
        start = (tx + 20, ty + (10 if target[1] > at[1] else -10))
        c.arrow([start, frame.p(*target)], color=INK)
    return c.render()
