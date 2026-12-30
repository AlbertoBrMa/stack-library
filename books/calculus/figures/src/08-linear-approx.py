"""Capítulo 8: eˣ y su aproximación lineal 1 + x alrededor de 0, con el error en x = 0,5."""

import math

from figures.calc_common import dot, straight
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

SPAN = (-1.5, 1.5)
PROBE = 0.5


def draw() -> str:
    c = Canvas(600, 380)
    ax = Plot(80, 40, 470, 270, SPAN, (-0.5, 4.5))
    ax.frame(c, ticks([-1.5, -1, -0.5, 0, 0.5, 1, 1.5]), ticks(range(5)), "x", "y", x_grid=True)
    ax.function(c, math.exp, color=INK)
    straight(ax, c, (0.0, 1.0), 1.0, SPAN, color=BLUE)
    dot(ax, c, 0.0, 1.0, color=BLUE)
    exact, linear = math.exp(PROBE), 1 + PROBE
    c.line([ax.px(PROBE, linear), ax.px(PROBE, exact)], color=YEL, width=3)
    ax.label(c, PROBE + 0.06, 0.95,
             f"error en x = 0,5: {decimal(exact - linear, 3)}", YEL)
    ax.label(c, -1.45, 3.9, "eˣ", INK)
    ax.label(c, 0.85, 1.35, "tangente: 1 + x", BLUE)
    ax.label(c, -1.45, 3.3, "cerca de 0 casi coinciden;", MUTE)
    ax.label(c, -1.45, 2.9, "el error crece como x²/2", MUTE)
    return c.render()
