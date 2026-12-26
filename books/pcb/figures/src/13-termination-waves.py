"""Capítulo 13: tensión en el receptor sin terminar, con terminación serie y con paralelo."""

import math
from functools import partial

from figures.pcb_signal import Line, bounce
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

CASES = [
    (Line(vs=3.3, rs=15, z0=50, td=0.9, rl=math.inf, tr=1.0), "sin terminar", INK),
    (Line(vs=3.3, rs=48, z0=50, td=0.9, rl=math.inf, tr=1.0), "serie: 15 + 33 Ω", BLUE),
    (Line(vs=3.3, rs=15, z0=50, td=0.9, rl=50, tr=1.0), "paralelo: 50 Ω a masa", YEL),
]


def draw() -> str:
    c = Canvas(640, 320)
    p = Plot(70, 40, 520, 200, (0, 15), (0, 6))
    p.frame(c, ticks(range(0, 16, 3)), ticks(range(7)), "tiempo (ns)", "V en el receptor",
            tick_gap=18, y_label_at=(-40, -16))
    for k, (line, label, color) in enumerate(CASES):
        p.function(c, partial(bounce, line, end="far"), color=color, steps=900)
        xp, yp = p.px(15, 5.55 - 0.5 * k)
        c.backdrop(xp - 150, yp - 9, 152, 18, radius=3)
        p.note(c, 15, 5.55 - 0.5 * k, label, color=color, anchor="end")
    return c.render()
