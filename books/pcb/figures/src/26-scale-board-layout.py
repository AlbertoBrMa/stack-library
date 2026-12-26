"""Capítulo 26: las dos caras de la placa de la báscula, leídas de su .kicad_pcb.

El plano de masa de cada cara se dibuja en un tono claro, para que se vean encima las pistas y las
almohadillas y, alrededor de ellas, el hueco que deja la separación del plano.
"""

from pathlib import Path

from figures import kicad_view
from figures.style import BLUE, BLUE_BG, MUTE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle
from kicad import sexpr

BOARD = Path(__file__).resolve().parents[2] / "designs" / "scale-board" / "scale-board.kicad_pcb"
SCALE = 10.0
MARGIN = 12.0
TITLE = 26.0
PANELS = (
    ("F.Cu, cara de los componentes: pistas de señal, bus de AVCC y serigrafía",
     "F.Cu", YEL, YEL_BG, True),
    ("B.Cu, cara de abajo: plano de masa y los dos saltos de AVCC", "B.Cu", BLUE, BLUE_BG, False),
)


def zones(c: Canvas, f: kicad_view.Frame, board: list[sexpr.Node], layer: str, color: str) -> None:
    for zone in sexpr.children(board, "zone"):
        for poly in sexpr.children(zone, "filled_polygon"):
            if kicad_view.on_layer(poly, (layer,)):
                pts = sexpr.walk(sexpr.first(poly, "pts") or [], "xy")
                c.polygon([f.p(*kicad_view.xy(p)) for p in pts], fill=color)


def draw() -> str:
    board = kicad_view.load(BOARD)
    tracks_only = [n for n in board if not (isinstance(n, list) and n[:1] == ["zone"])]
    x0, y0, x1, y1 = kicad_view.outline_box(board)
    width, height = (x1 - x0) * SCALE + 2 * MARGIN, (y1 - y0) * SCALE + 2 * MARGIN
    c = Canvas(width, 2 * (height + TITLE))
    style = TextStyle(anchor="start", color=MUTE)
    for index, (title, layer, color, plane, silk) in enumerate(PANELS):
        offset = index * (height + TITLE)
        c.text(MARGIN, offset + TITLE / 2, title, style)
        f = kicad_view.Frame(x0, y0 - (offset + TITLE) / SCALE, SCALE, MARGIN)
        zones(c, f, board, layer, plane)
        view = kicad_view.View(layers=(layer,), colors={layer: color}, silk=silk)
        kicad_view.draw(c, tracks_only, f, view)
    return c.render()
