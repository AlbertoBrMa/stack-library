"""Capítulo 27: tasa de falsos positivos de un Bloom frente a los bits por elemento."""

import math
from functools import partial

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

Y_TICKS = [(1.0, "1"), (0.1, "0,1"), (0.01, "1 %"), (0.001, "0,1 %"), (0.0001, "0,01 %")]


def rate(bits: float, k: float) -> float:
    return float((1 - math.exp(-k / bits)) ** k)


def curve(bits: float, k: float) -> float:
    return rate(bits, k)


def draw() -> str:
    c = Canvas(600, 380)
    ax = Plot(90, 40, 460, 260, (2, 20), (1e-4, 1), y_log=True)
    ax.frame(c, ticks(range(2, 21, 2)), Y_TICKS, "bits por elemento (m/n)",
             "falsos positivos", x_grid=True)
    for k, color in ((1, MUTE), (3, INK), (7, YEL)):
        ax.function(c, partial(curve, k=k), color=color, dashed=k == 1)
    ax.function(c, lambda b: rate(b, b * math.log(2)), color=BLUE)
    c.circle(*ax.px(9.585, 0.01033), 5, fill=BLUE)
    ax.note(c, 9.2, 0.0065, "medido: 1,03 %", color=BLUE, anchor="end")
    ax.label(c, 15.5, 0.25, "k = 1", MUTE)
    ax.label(c, 15.5, 0.024, "k = 3", INK)
    ax.label(c, 16.5, 0.00042, "k = 7", YEL)
    ax.label(c, 11.5, 0.00016, "k óptimo", BLUE)
    return c.render()
