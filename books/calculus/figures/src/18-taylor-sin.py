"""Capítulo 18: el seno y sus polinomios de Taylor de grados 1, 3, 5 y 7 en x = 0."""

import math
from functools import partial
from typing import Final

from figures.calc_common import clipped
from figures.calc_series import sin_taylor
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

X_MAX: Final = 6.0
Y_MAX: Final = 2.0
DEGREES: Final = ((1, MUTE, False), (3, YEL, False), (5, BLUE, True), (7, BLUE, False))


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (-X_MAX, X_MAX), (-Y_MAX, Y_MAX))
    ax.frame(c, ticks(range(-6, 7, 2)), ticks((-2.0, -1.0, 0.0, 1.0, 2.0)), "x", "y")
    for degree, color, dashed in DEGREES:
        clipped(ax, c, partial(sin_taylor, degree=degree), *ax.x_range, color=color, dashed=dashed)
    clipped(ax, c, math.sin, *ax.x_range, color=INK, width=2.5)
    ax.label(c, 1.25, 1.75, "grado 1: y = x", MUTE)
    ax.label(c, 1.9, -1.55, "grado 3", YEL)
    ax.label(c, 3.0, 1.45, "grado 5", BLUE)
    ax.label(c, 3.75, -1.55, "grado 7", BLUE)
    ax.label(c, -5.9, 1.25, "sin x", INK)
    return c.render()
