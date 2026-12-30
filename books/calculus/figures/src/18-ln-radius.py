"""Capítulo 18: ln(1 + x) y las sumas parciales de su serie, dentro y fuera de su radio."""

import math
from functools import partial
from typing import Final

from figures.calc_common import clipped
from figures.calc_series import ln1p_taylor
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

X_RANGE: Final = (-0.9, 2.0)
Y_RANGE: Final = (-2.5, 2.0)
TERMS: Final = ((5, YEL, False), (10, BLUE, True), (20, BLUE, False))


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, X_RANGE, Y_RANGE)
    band = [ax.px(X_RANGE[0], Y_RANGE[0]), ax.px(X_RANGE[0], Y_RANGE[1]),
            ax.px(1.0, Y_RANGE[1]), ax.px(1.0, Y_RANGE[0])]
    c.polygon(band, fill=BLUE_BG)
    ax.frame(c, ticks((-0.5, 0.0, 0.5, 1.0, 1.5, 2.0)), ticks((-2.0, -1.0, 0.0, 1.0, 2.0)),
             "x", "y")
    for terms, color, dashed in TERMS:
        clipped(ax, c, partial(ln1p_taylor, degree=terms), *ax.x_range, color=color, dashed=dashed)
    clipped(ax, c, math.log1p, *ax.x_range, color=INK, width=2.5)
    ax.label(c, -0.85, 1.7, "converge: \N{MINUS SIGN}1 < x ≤ 1", BLUE)
    ax.label(c, 1.05, 1.7, "diverge", MUTE)
    ax.label(c, 0.15, -1.2, "ln(1 + x)", INK)
    ax.label(c, 1.42, 1.15, "5 términos", YEL)
    ax.label(c, 1.42, -1.75, "10 y 20 términos", BLUE)
    return c.render()

