"""Capítulo 6: ternas de RANDU y de PCG32 vistas de canto respecto a los planos 9x - 6y + z = k."""

import math
from itertools import islice
from typing import Final

from figures.calc_func import title
from figures.plot_axes import Plot, ticks
from figures.prob_basic_rng import PCG_BITS, RANDU_BITS, pcg32, randu, uniforms
from figures.prob_plot import scatter
from figures.style import BLUE, INK
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 700.0
TRIPLES: Final = 2000          # los primeros: bastan para ver los 15 planos
NORMAL: Final = (9.0, -6.0, 1.0)
ACROSS: Final = (2.0, 3.0, 0.0)          # perpendicular a NORMAL: 9·2 - 6·3 = 0
X_RANGE: Final = (-0.6, 0.95)
Y_RANGE: Final = (0.0, 1.4)
PANEL_H: Final = 230.0
TOP_PLOT: Final = Plot(60.0, 70.0, 510.0, PANEL_H, X_RANGE, Y_RANGE)
BOTTOM_PLOT: Final = Plot(60.0, 410.0, 510.0, PANEL_H, X_RANGE, Y_RANGE)
X_TICKS: Final = ticks((-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8), 1)
Y_TICKS: Final = ticks((0.0, 0.7, 1.4), 1)
X_NAME: Final = "a lo largo de (9, \N{MINUS SIGN}6, 1)"


def edge_on(values: list[float]) -> list[tuple[float, float]]:
    """Cada terna consecutiva (u, v, w) proyectada sobre NORMAL y ACROSS (normalizados)."""
    n_len = math.sqrt(sum(a * a for a in NORMAL))
    a_len = math.sqrt(sum(a * a for a in ACROSS))
    points = []
    for k in range(0, len(values) - 2, 3):
        triple = values[k:k + 3]
        along = sum(a * u for a, u in zip(NORMAL, triple, strict=True)) / n_len
        across = sum(a * u for a, u in zip(ACROSS, triple, strict=True)) / a_len
        points.append((along, across))
    return points


def panel(c: Canvas, plot: Plot, values: list[float], name: str, color: str) -> None:
    plot.frame(c, X_TICKS, Y_TICKS, X_NAME, "perpendicular")
    scatter(c, plot, edge_on(values), color=color, radius=1.2)
    title(c, plot.left, plot.top - 46, name)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    randu_values = [x / 2**RANDU_BITS for x in islice(randu(), 3 * TRIPLES)]
    panel(c, TOP_PLOT, randu_values, "RANDU: 15 planos", BLUE)
    panel(c, BOTTOM_PLOT, uniforms(pcg32(2026, 54), 3 * TRIPLES, PCG_BITS),
          "PCG32: sin estructura", INK)
    return c.render()
