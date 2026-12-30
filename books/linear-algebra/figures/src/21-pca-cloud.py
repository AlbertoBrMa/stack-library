"""Capítulo 21: disipador y corriente centrados, en sus unidades y estandarizados, con sus ejes."""

import math
from collections.abc import Sequence
from typing import Final

from figures.calc_func import title
from figures.la_svd_pca_model import columns, deviations, pca, sensor_data
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

PICKED: Final = (0, 2)              # T del disipador y corriente
DOT_R: Final = 1.6
SPREAD: Final = 2.0                 # cada flecha mide dos desviaciones típicas
WIDE: Final = Plot(70, 56, 520, 130, (-26.0, 26.0), (-6.5, 6.5))
SQUARE: Final = Plot(190, 296, 280, 280, (-3.5, 3.5), (-3.5, 3.5))


def _cloud(c: Canvas, ax: Plot, rows: Sequence[Sequence[float]], standardize: bool) -> None:
    result = pca(rows, standardize=standardize)
    spread = deviations(rows, result.means) if standardize else [1.0, 1.0]
    for r in rows:
        x, y = ((r[j] - result.means[j]) / spread[j] for j in range(2))
        c.circle(*ax.px(x, y), DOT_R, fill=BLUE)
    for direction, variance, color in zip(result.directions, result.variances, (YEL, INK),
                                          strict=True):
        length = SPREAD * math.sqrt(variance)
        c.arrow([ax.px(0.0, 0.0), ax.px(length * direction[0], length * direction[1])],
                color=color, width=2.0)


def draw() -> str:
    rows = columns(sensor_data(), PICKED)
    c = Canvas(620, 640)
    title(c, 10, 14, "En sus unidades (la misma escala en los dos ejes)")
    WIDE.frame(c, ticks((-20, -10, 0, 10, 20)), ticks((-5, 0, 5)),
               "T del disipador centrada (°C)", "corriente centrada (A)")
    _cloud(c, WIDE, rows, standardize=False)
    title(c, 10, 250, "Estandarizados (divididos por su desviación típica)")
    SQUARE.frame(c, ticks((-3, -2, -1, 0, 1, 2, 3)), ticks((-3, -2, -1, 0, 1, 2, 3)),
                 "T del disipador estandarizada", "corriente estandarizada")
    _cloud(c, SQUARE, rows, standardize=True)
    return c.render()
