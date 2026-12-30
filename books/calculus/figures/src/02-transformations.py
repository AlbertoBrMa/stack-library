"""Capítulo 2: desplazar una parábola a la derecha (restar dentro) y hacia arriba (sumar fuera)."""

from typing import Final

from figures.calc_common import clipped, dot
from figures.calc_func import origin_axes
from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

SHIFT_X: Final = 2.0
SHIFT_Y: Final = 1.0
LEGEND_X: Final = 470.0
LEGEND_TOP: Final = 60.0


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(60, 30, 370, 270, (-3.0, 5.0), (-0.8, 6.0))
    origin_axes(ax, c, ticks((-2, 2, 4)), ticks((2, 4)))
    lo, hi = ax.x_range
    clipped(ax, c, lambda x: x * x, lo, hi, color=MUTE)
    clipped(ax, c, lambda x: (x - SHIFT_X) ** 2, lo, hi, color=BLUE)
    clipped(ax, c, lambda x: (x - SHIFT_X) ** 2 + SHIFT_Y, lo, hi, color=YEL)
    dot(ax, c, 0.0, 0.0, color=MUTE)
    dot(ax, c, SHIFT_X, 0.0, color=BLUE)
    dot(ax, c, SHIFT_X, SHIFT_Y, color=YEL)
    c.arrow([ax.px(0.15, -0.35), ax.px(SHIFT_X - 0.15, -0.35)], color=BLUE)
    c.arrow([ax.px(SHIFT_X + 0.2, 0.1), ax.px(SHIFT_X + 0.2, SHIFT_Y - 0.1)], color=YEL)
    shifted = "y = (x \N{MINUS SIGN} 2)²"
    rows = [("y = x²", MUTE), (shifted, BLUE), (f"{shifted} + 1", YEL)]
    legend(c, LEGEND_X, LEGEND_TOP, rows)
    return c.render()

