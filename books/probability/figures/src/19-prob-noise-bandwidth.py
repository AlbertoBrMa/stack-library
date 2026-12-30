"""Capítulo 19: |H|² del RC y del Butterworth de segundo orden con sus rectángulos equivalentes."""

import math
from functools import partial
from typing import Final

from figures.calc_labels import legend
from figures.inst_plot import fill_area
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.prob_plot import vline
from figures.style import BLUE, BLUE_BG, INK, YEL, YEL_BG
from figures.svg import Canvas

X_MAX: Final = 5.0
OPACITY: Final = 0.6
PLOT: Final = Plot(64.0, 30.0, 540.0, 280.0, (0.0, X_MAX), (0.0, 1.15))


def butterworth_bandwidth(order: int) -> float:
    """B_n/f_c de un Butterworth de orden n: (π/(2n))/sin(π/(2n))."""
    angle = math.pi / (2 * order)
    return steady(angle / math.sin(angle))


def gain2(f: float, order: int) -> float:
    """|H|² de un Butterworth de orden n con f en unidades de f_c."""
    return steady(1 / (1 + f ** (2 * order)))


def draw() -> str:
    c = Canvas(640, 380)
    filters = ((1, BLUE, BLUE_BG), (2, YEL, YEL_BG))
    for order, _, fill in filters:
        edge = butterworth_bandwidth(order)
        fill_area(c, PLOT, [(0.0, 1.0), (edge, 1.0)], [(0.0, 0.0), (edge, 0.0)], fill=fill,
                  opacity=OPACITY)
    PLOT.frame(c, ticks(range(6)), ticks([0, 0.5, 1], 1), "f / f_c", "|H(f)|²")
    for order, color, _ in filters:
        PLOT.curve(c, sample(partial(gain2, order=order), 0.0, X_MAX, 400), color=color)
    vline(PLOT, c, 1.0, color=INK, dashed=True)
    rows = [(f"orden {n}: B_n = {decimal(butterworth_bandwidth(n), 3)}·f_c", color)
            for n, color, _ in filters]
    legend(c, PLOT.left + 280, PLOT.top + 30, rows, backdrop=True)
    return c.render()
