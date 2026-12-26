"""Capítulo 12: la misma salida al final de una pista corta y de una larga."""

import math
from functools import partial

from figures.pcb_signal import Line, bounce
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

TR = 5.0
CASES = [(0.5, "pista corta: retardo = tr/10 (unos 8 cm)", BLUE),
         (5.0, "pista larga: retardo = tr (unos 84 cm)", YEL)]


def draw() -> str:
    c = Canvas(640, 470)
    for k, (td, title, color) in enumerate(CASES):
        top = 40 + k * 220
        p = Plot(70, top, 520, 140, (0, 60), (0, 7))
        p.frame(c, ticks(range(0, 61, 10)), ticks([0, 2.5, 5], 1), "tiempo (ns)", "V",
                tick_gap=18, y_label_at=(-40, -16))
        line = Line(vs=5.0, rs=30, z0=50, td=td, rl=math.inf, tr=TR)
        p.function(c, lambda t: 5.0 * min(max(t / TR, 0.0), 1.0), color=MUTE, dashed=True)
        p.function(c, partial(bounce, line, end="far"), color=color, steps=600)
        p.note(c, 60, 6.4, title, color=color, anchor="end")
    return c.render()
