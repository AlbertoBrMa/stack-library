"""Capítulo 2: el producto escalar como proyección y el vectorial como paralelogramo."""

import math
from typing import Final

from figures.em_vectors import Oblique, arc_arrow, arrow3, circle_points, label3
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
TOP_H: Final = 200.0
BOTTOM_H: Final = 280.0
ORIGIN_2D: Final = (110.0, 160.0)
A_LEN: Final = 320.0
B_LEN: Final = 200.0
ALPHA: Final = math.radians(38)
ALPHA_SYM: Final = "\N{GREEK SMALL LETTER ALPHA}"
TIMES: Final = "\N{MULTIPLICATION SIGN}"
A3: Final = (0.0, 2.6, 0.0)
B3: Final = (-2.6, 0.9, 0.0)        # hacia dentro del papel, para que a x b suba
UP: Final = 1.0                    # la flecha de a x b, en unidades del dibujo (solo cualitativa)


def dot_panel(c: Canvas) -> None:
    ox, oy = ORIGIN_2D
    c.text(WIDTH / 2, 18, f"producto escalar: a·b = a · (b cos {ALPHA_SYM})",
           TextStyle(color=MUTE))
    bx, by = ox + B_LEN * math.cos(ALPHA), oy - B_LEN * math.sin(ALPHA)
    c.line([(ox, oy), (bx, oy)], color=YEL, width=6)
    c.arrow([(ox, oy), (ox + A_LEN, oy)], color=INK)
    c.arrow([(ox, oy), (bx, by)], color=BLUE)
    c.line([(bx, by), (bx, oy)], color=MUTE, dashed=True)
    c.text(ox + A_LEN + 14, oy, "a", TextStyle(italic=True, weight="bold"))
    c.text(bx - 12, by - 6, "b", TextStyle(italic=True, weight="bold", color=BLUE))
    c.text(ox + 48, oy - 16, ALPHA_SYM, TextStyle(size=SMALL_SIZE))
    c.text((ox + bx) / 2, oy + 22, f"b cos {ALPHA_SYM} (proyección de b sobre a)",
           TextStyle(size=SMALL_SIZE, color=YEL))


def cross_panel(c: Canvas, top: float) -> None:
    c.text(WIDTH / 2, top + 18, f"producto vectorial: |a {TIMES} b| = a·b·sen {ALPHA_SYM} = área",
           TextStyle(color=MUTE))
    proj = Oblique((150.0, top + 250.0), 80.0)
    zero = (0.0, 0.0, 0.0)
    corner = tuple(p + q for p, q in zip(A3, B3, strict=True))
    face = [proj.px(p) for p in (zero, A3, (corner[0], corner[1], corner[2]), B3)]
    c.polygon(face, fill=BLUE_BG, stroke=BLUE)
    arrow3(c, proj, zero, A3)
    arrow3(c, proj, zero, B3, color=BLUE)
    arrow3(c, proj, zero, (0.0, 0.0, 2 * UP), color=YEL)
    label3(c, proj, A3, "a", offset=(14, 0), italic=True)
    label3(c, proj, B3, "b", offset=(-10, -8), color=BLUE, italic=True)
    label3(c, proj, (0.0, 0.0, 2 * UP), f"a {TIMES} b", offset=(28, 0), color=YEL)
    turn = circle_points(zero, (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), 0.9, 0.15, 1.05)
    arc_arrow(c, proj, turn, color=MUTE)
    label3(c, proj, (-1.3, 2.1, 0.0), f"área = |a {TIMES} b|", color=BLUE)


def draw() -> str:
    c = Canvas(WIDTH, TOP_H + BOTTOM_H)
    dot_panel(c)
    cross_panel(c, TOP_H)
    return c.render()
