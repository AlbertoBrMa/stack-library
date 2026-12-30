"""Capítulo 4: función de distribución de la geométrica de parámetro 0,7 (intentos)."""

from functools import partial
from typing import Final

from figures.calc_common import dot
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_basic_model import cumulative, geometric
from figures.rel_stats import steps
from figures.style import BLUE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 320.0
P_ARRIVES: Final = 0.7
K_MAX: Final = 8
LEVEL: Final = 0.95
PLOT: Final = Plot(60.0, 30.0, 510.0, 230.0, (0.0, K_MAX), (0.0, 1.05))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(K_MAX + 1)), ticks((0.0, 0.25, 0.5, 0.75, 1.0), 2),
               "número de intentos k", "F(k) = P(N \N{LESS-THAN OR EQUAL TO} k)")
    pmf = partial(geometric, P_ARRIVES)
    ks = list(range(1, K_MAX + 1))
    values = [cumulative(pmf, k) for k in ks]
    PLOT.curve(c, [(0.0, LEVEL), (K_MAX, LEVEL)], color=YEL, width=1.0, dashed=True)
    PLOT.note(c, 0.15, LEVEL - 0.05, decimal(LEVEL), color=YEL)
    steps(c, PLOT, [float(k) for k in ks], values, start=(0.0, 0.0), end=K_MAX, color=BLUE)
    previous = 0.0
    for k, value in zip(ks, values, strict=True):
        dot(PLOT, c, k, previous, color=BLUE, hollow=True)
        dot(PLOT, c, k, value, color=BLUE)
        previous = value
    return c.render()
