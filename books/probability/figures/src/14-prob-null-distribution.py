"""Capítulo 14: distribución nula del lote de resistencias y p-valor como área de las colas."""

from functools import partial
from typing import Final

from figures.calc_common import shade_under
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import density_histogram, vline
from figures.prob_stat_ci_model import t_cdf, t_pdf
from figures.prob_stat_test_model import lot_and_null
from figures.style import BLUE, INK, STROKE, YEL, YEL_BG
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 260, (-4.0, 4.0), (0.0, 0.42))
BINS: Final = 64
DOF: Final = 19


def draw() -> str:
    c = Canvas(640, 350)
    AX.frame(c, ticks((-4, -2, 0, 2, 4)), ticks((0, 0.1, 0.2, 0.3, 0.4), digits=1),
             "estadístico t", "densidad")
    observed, null = lot_and_null()
    density_histogram(AX, c, null, BINS)
    density = partial(t_pdf, nu=DOF)
    lo, hi = AX.x_range
    shade_under(AX, c, density, (lo, -observed), fill=YEL_BG)
    shade_under(AX, c, density, (observed, hi), fill=YEL_BG)
    AX.function(c, density, color=INK)
    vline(AX, c, observed, color=BLUE, width=STROKE)
    p_value = 2 * (1 - t_cdf(observed, DOF))
    AX.label(c, -3.95, 0.37, f"t observado = {decimal(observed, 3)}", BLUE)
    AX.label(c, -3.95, 0.33, f"p = {decimal(p_value, 3)} (las dos colas)", YEL)
    return c.render()
