"""Capítulo 10: sumas superior e inferior de una función que sube y baja."""

import math
from typing import Final

from figures.calc_integ import pieces
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, YEL, YEL_BG
from figures.svg import Canvas

X_END: Final = 4.0
PIECES: Final = 8
MEAN: Final = 2.0
PERIOD: Final = 3.2
SHIFT: Final = 0.4


def wave(x: float) -> float:
    return MEAN + math.sin(2 * math.pi * (x - SHIFT) / PERIOD)


def draw() -> str:
    c = Canvas(600, 300)
    ax = Plot(70, 40, 500, 200, (0.0, X_END), (0.0, 3.4))
    ax.frame(c, ticks(range(5)), ticks((0, 1, 2, 3)), "x", "f(x)")
    pieces(c, ax, wave, 0.0, X_END, PIECES, "upper", fill=YEL_BG, stroke=YEL)
    pieces(c, ax, wave, 0.0, X_END, PIECES, "lower", fill=BLUE_BG, stroke=BLUE)
    ax.function(c, wave, color=INK)
    ax.label(c, 2.05, 3.15, "superior: máximo de cada trozo", YEL)
    ax.label(c, 0.05, 0.45, "inferior: mínimo de cada trozo", BLUE)
    return c.render()
