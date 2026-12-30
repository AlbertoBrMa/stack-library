"""Capítulo 12: las 20.000 estimaciones de la varianza con n = 5, frente a la chi-cuadrado."""

from statistics import fmean, median
from typing import Final

from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import density_histogram, vline
from figures.prob_stat_model import READINGS, scaled_chi2_pdf, variance_estimates
from figures.style import INK, MUTE, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 270, (0.0, 4.0), (0.0, 0.8))
BINS: Final = 40
DOF: Final = READINGS - 1
SHARE_Y: Final = 0.72
N_MINUS_1: Final = "n \N{MINUS SIGN} 1"


def draw() -> str:
    c = Canvas(640, 360)
    AX.frame(c, ticks((0, 1, 2, 3, 4)), ticks((0, 0.2, 0.4, 0.6, 0.8), digits=1),
             "estimación de la varianza / varianza verdadera", "densidad")
    values = variance_estimates()
    density_histogram(AX, c, values, BINS)
    AX.function(c, lambda y: scaled_chi2_pdf(y, DOF), color=INK)
    biased = fmean(values) * DOF / READINGS
    vline(AX, c, 1.0, color=INK, width=THIN)
    vline(AX, c, biased, color=YEL, dashed=True, width=THIN)
    vline(AX, c, median(values), color=MUTE, width=THIN)
    AX.label(c, 1.05, SHARE_Y + 0.05, f"1: verdadera y media con {N_MINUS_1}")
    AX.label(c, 1.05, SHARE_Y - 0.03, f"{decimal(biased, 2)}: media dividiendo por n", YEL)
    AX.label(c, 1.05, SHARE_Y - 0.11, f"{decimal(median(values), 2)}: mediana con {N_MINUS_1}",
             MUTE)
    below = sum(v < 1 for v in values) / len(values)
    AX.label(c, 2.2, 0.35, f"{decimal(100 * below, 1)} % por debajo de 1")
    AX.label(c, 2.2, 0.28, f"curva: χ² de {DOF} g. l. / {DOF}", MUTE)
    return c.render()
