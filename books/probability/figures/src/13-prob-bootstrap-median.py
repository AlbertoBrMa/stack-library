"""Capítulo 13: las 2000 medianas bootstrap de las 40 latencias y su intervalo de percentiles."""

from typing import Final

from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import density_histogram, vline
from figures.prob_stat_ci_model import LATENCY_MEDIAN, bootstrap_medians, percentile_interval
from figures.style import INK, MUTE, STROKE, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 260, (16.0, 34.0), (0.0, 0.3))
BINS: Final = 36


def draw() -> str:
    c = Canvas(640, 350)
    AX.frame(c, ticks((16, 20, 24, 28, 32)), ticks((0, 0.1, 0.2, 0.3), digits=1),
             "mediana de la remuestra (ms)", "densidad")
    sample_median, medians = bootstrap_medians()
    density_histogram(AX, c, medians, BINS)
    low, high = percentile_interval(medians)
    for x in (low, high):
        vline(AX, c, x, color=YEL, width=STROKE)
    vline(AX, c, sample_median, color=INK, width=STROKE)
    vline(AX, c, LATENCY_MEDIAN, color=MUTE, dashed=True, width=STROKE)
    AX.label(c, high, 0.27, f"97,5 %: {decimal(high, 1)}", YEL)
    AX.label(c, low, 0.27, f"2,5 %: {decimal(low, 1)}", YEL)
    AX.label(c, sample_median, 0.235, f"muestra: {decimal(sample_median, 1)}")
    AX.label(c, 16.2, 0.20, f"verdadera: {decimal(LATENCY_MEDIAN)}", MUTE)
    return c.render()
