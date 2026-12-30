"""Capítulo 2: x² (con x ≥ 0) y su inversa √x, reflejadas en la diagonal y = x."""

import math
from typing import Final

from figures.calc_common import dot
from figures.calc_func import origin_axes
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

TOP: Final = 5.0
POINT: Final = 2.0


def draw() -> str:
    c = Canvas(420, 400)
    ax = Plot(50, 30, 330, 330, (-0.4, TOP), (-0.4, TOP))
    origin_axes(ax, c, ticks((1, 2, 3, 4)), ticks((1, 2, 3, 4)))
    ax.curve(c, [(0.0, 0.0), (TOP, TOP)], color=MUTE, dashed=True)
    ax.function(c, lambda x: x * x, spaced(0.0, math.sqrt(TOP), 100), color=BLUE)
    ax.function(c, math.sqrt, spaced(0.0, TOP, 200), color=YEL)
    square = POINT * POINT
    ax.curve(c, [(POINT, square), (square, POINT)], color=INK, dashed=True)
    dot(ax, c, POINT, square, color=BLUE)
    dot(ax, c, square, POINT, color=YEL)
    ax.note(c, POINT - 0.15, square, "(2, 4)", anchor="end")
    ax.note(c, square + 0.1, POINT - 0.3, "(4, 2)")
    ax.label(c, 1.05, 4.6, "y = x²", BLUE)
    ax.label(c, 2.3, 1.1, "y = √x", YEL)
    ax.label(c, 4.0, 4.45, "y = x", MUTE)
    return c.render()
