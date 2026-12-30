"""Capítulo 3: e^x con tres tangentes; la pendiente de cada una es igual a la altura de la curva."""

import math
from typing import Final

from figures.calc_common import clipped, dot, straight
from figures.calc_func import origin_axes
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK
from figures.svg import Canvas

POINTS: Final = (-1.0, 0.0, 1.0)
TANGENT_HALF: Final = 1.05


def draw() -> str:
    c = Canvas(560, 380)
    ax = Plot(60, 30, 450, 310, (-2.4, 2.2), (-0.6, 6.0))
    origin_axes(ax, c, ticks((-2, -1, 1, 2)), ticks((1, 2, 3, 4, 5)))
    clipped(ax, c, math.exp, *ax.x_range, color=INK)
    for x in POINTS:
        height = math.exp(x)
        straight(ax, c, (x, height), height, (x - TANGENT_HALF, x + TANGENT_HALF), color=BLUE)
        dot(ax, c, x, height, color=BLUE)
        dot(ax, c, x - 1, 0.0, hollow=True, color=BLUE)
    ax.label(c, 0.4, 5.2, "y = e^x", INK)
    ax.label(c, -2.3, 3.0, "en cada punto:", BLUE)
    ax.label(c, -2.3, 2.45, "pendiente = altura", BLUE)
    return c.render()
