"""Capítulo 5: el campo en un punto es la suma de los campos de cada carga."""

import math
from typing import Final

from figures.em_fields import charge
from figures.em_model_electro import Charge, point_field
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
HEIGHT: Final = 300.0
PLOT: Final = Plot(20, 20, 520, 260, (0.0, 10.0), (0.0, 5.0))
Q1: Final = Charge(2e-9, 1.5, 1.0)
Q2: Final = Charge(-2e-9, 8.5, 1.0)
P: Final = (4.3, 3.0)
SCALE: Final = 110.0               # px de la flecha del campo de q1
DOT_R: Final = 3.5
LABEL_GAP: Final = 16.0


def vector(field: tuple[float, float], reference: float) -> tuple[float, float]:
    """Desplazamiento en píxeles (y hacia abajo) de un campo, en la escala común."""
    return SCALE * field[0] / reference, -SCALE * field[1] / reference


def arrow(c: Canvas, start: tuple[float, float], d: tuple[float, float], color: str,
          label: str, width: float = THIN + 0.5) -> None:
    """Flecha con su rótulo a continuación de la punta, a un lado para no pisar el trazo."""
    tip = (start[0] + d[0], start[1] + d[1])
    c.arrow([start, tip], color=color, width=width)
    anchor = "start" if d[0] >= 0 else "end"
    side = LABEL_GAP / 2 if d[0] >= 0 else -LABEL_GAP / 2
    c.text(tip[0] + side, tip[1] + (LABEL_GAP / 2 if d[1] > 0 else -LABEL_GAP / 2), label,
           TextStyle(anchor=anchor, color=color))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    e1 = point_field([Q1])(*P)
    e2 = point_field([Q2])(*P)
    reference = math.hypot(*e1)
    v1, v2 = vector(e1, reference), vector(e2, reference)
    p = PLOT.px(*P)
    tip1 = (p[0] + v1[0], p[1] + v1[1])
    tip2 = (p[0] + v2[0], p[1] + v2[1])
    total = (tip1[0] + v2[0], tip1[1] + v2[1])
    c.line([tip1, total], color=MUTE, width=THIN, dashed=True)
    c.line([tip2, total], color=MUTE, width=THIN, dashed=True)
    for q in (Q1, Q2):
        c.line([PLOT.px(q.x, q.y), p], color=MUTE, width=THIN, dashed=True)
    arrow(c, p, v1, INK, "E1")
    arrow(c, p, v2, YEL, "E2")
    arrow(c, p, (total[0] - p[0], total[1] - p[1]), BLUE, "E = E1 + E2", width=2.5)
    c.circle(*p, DOT_R, fill=INK)
    c.text(p[0] - LABEL_GAP, p[1], "P", TextStyle(anchor="end"))
    for q, name in ((Q1, "q1"), (Q2, "q2")):
        charge(c, PLOT, q.x, q.y, q.q > 0)
        x, y = PLOT.px(q.x, q.y)
        c.text(x, y + 2 * LABEL_GAP, name, TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
