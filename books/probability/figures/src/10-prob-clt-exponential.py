"""Capítulo 10: la suma estandarizada de n exponenciales frente a la normal, para cuatro n."""

import math
from typing import Final

from figures.calc_func import title
from figures.plot_axes import Plot, spaced, ticks
from figures.prob_plot import density_histogram, normal_pdf, rng
from figures.style import INK
from figures.svg import Canvas

SUMS: Final = 20_000
TERMS: Final = (1, 2, 10, 50)
LO, HI, BINS = -3.0, 4.0, 56
Y_TOP: Final = 0.8


def standardized_sums(n: int) -> list[float]:
    azar = rng()
    root = math.sqrt(n)
    return [(sum(azar.expovariate(1.0) for _ in range(n)) - n) / root for _ in range(SUMS)]


def draw() -> str:
    c = Canvas(640, 520)
    for k, n in enumerate(TERMS):
        left, top = 60 + (k % 2) * 300, 40 + (k // 2) * 240
        ax = Plot(left, top, 250, 170, (LO, HI), (0, Y_TOP))
        ax.frame(c, ticks([-3, -2, -1, 0, 1, 2, 3, 4]), ticks([0, 0.4, 0.8], 1), "z", "")
        density_histogram(ax, c, standardized_sums(n), BINS, count_outside=True)
        ax.function(c, normal_pdf, spaced(LO, HI, 300), color=INK)
        title(c, left, top - 20, f"n = {n}")
    return c.render()
