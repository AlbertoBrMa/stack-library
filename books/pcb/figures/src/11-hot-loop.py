"""Capítulo 11: los dos lazos de corriente dibujados sobre el cobre de arriba de la placa."""

from pathlib import Path

from figures import kicad_view
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL_BG
from figures.svg import Canvas, TextStyle

BOARD = Path(__file__).resolve().parents[2] / "designs" / "buck" / "buck.kicad_pcb"
LEFT, TOP, RIGHT, BOTTOM = 100.0, 100.0, 155.0, 140.0  # el contorno de la placa, en mm
SCALE, MARGIN = 12.0, 12.0
HOT = [(121.4, 111.0), (118.0, 111.9), (118.0, 114.5), (121.6, 114.6), (125.6, 114.6),
       (124.4, 111.0), (121.4, 111.0)]
OUTPUT = [(122.6, 116.5), (122.6, 123.2), (132.6, 123.2), (138.4, 121.0), (138.4, 127.5),
          (136.0, 131.0), (119.8, 131.0), (119.8, 117.6), (124.6, 116.0)]
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def draw() -> str:
    board = kicad_view.load(BOARD)
    f = kicad_view.Frame(LEFT, TOP, SCALE, MARGIN)
    width = f.d(RIGHT - LEFT) + 2 * MARGIN
    c = Canvas(width, f.d(BOTTOM - TOP) + 2 * MARGIN + 60)
    view = kicad_view.View(layers=("F.Cu",), colors={"F.Cu": YEL_BG}, scale=SCALE)
    kicad_view.draw(c, board, f, view)
    c.arrow([f.p(*p) for p in HOT], color=BLUE, width=3)
    c.arrow([f.p(*p) for p in OUTPUT], color=INK, width=2, dashed=True)
    base = f.d(BOTTOM - TOP) + 2 * MARGIN
    c.line([(MARGIN, base + 14), (MARGIN + 36, base + 14)], color=BLUE, width=3)
    por = "\N{MULTIPLICATION SIGN}"
    c.text(MARGIN + 44, base + 14, f"lazo caliente: C1 (y C2), M1 y D1; unos 7,6 {por} 3,6 mm",
           NOTE)
    c.line([(MARGIN, base + 40), (MARGIN + 36, base + 40)], color=INK, width=2, dashed=True)
    c.text(MARGIN + 44, base + 40, "lazo de salida: SW, L1, C4 y la vuelta por el plano de abajo",
           NOTE)
    return c.render()
