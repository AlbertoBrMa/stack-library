"""Capítulo 2: la pendiente de una recta, Δy/Δx, medida con dos de sus puntos."""

from typing import Final

from figures.calc_common import dot
from figures.calc_func import origin_axes
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

SLOPE: Final = 0.5
INTERCEPT: Final = 1.0
X1: Final = 2.0
X2: Final = 6.0


def line(x: float) -> float:
    return SLOPE * x + INTERCEPT


def draw() -> str:
    c = Canvas(560, 330)
    ax = Plot(60, 30, 450, 260, (-1.0, 7.0), (-0.5, 5.0))
    origin_axes(ax, c, ticks((2, 4, 6)), ticks((1, 2, 3, 4)))
    ax.function(c, line, color=INK)
    y1, y2 = line(X1), line(X2)
    ax.curve(c, [(X1, y1), (X2, y1)], color=BLUE)
    ax.curve(c, [(X2, y1), (X2, y2)], color=YEL)
    for x, y in ((X1, y1), (X2, y2)):
        dot(ax, c, x, y)
    dot(ax, c, 0.0, INTERCEPT, color=MUTE)
    ax.note(c, (X1 + X2) / 2, y1 - 0.35, "Δx = 4", color=BLUE, anchor="middle")
    ax.note(c, X2 + 0.15, (y1 + y2) / 2, "Δy = 2", color=YEL)
    ax.note(c, X1 - 0.2, y1 + 0.35, "(2, 2)", anchor="end")
    ax.note(c, X2 - 0.2, y2 + 0.3, "(6, 4)", anchor="end")
    ax.label(c, 0.3, 4.6, "pendiente = Δy/Δx = 2/4 = 0,5", INK)
    ax.note(c, 0.2, INTERCEPT - 0.4, "b = 1", color=MUTE)
    ax.label(c, 4.4, 1.2, "y = 0,5·x + 1", INK)
    return c.render()
