"""Capítulo 5: resistencias de 10 kΩ al 1 % con sigma = tolerancia/3, histograma y densidad."""

from functools import partial
from typing import Final

from figures.calc_common import shade_under
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_limit_model import NORMAL_SIGMA, R_NOMINAL, TOLERANCE
from figures.prob_plot import density_histogram, normal_pdf, rng, vline
from figures.style import INK, MUTE, YEL, YEL_BG
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 340.0
SAMPLES: Final = 100_000
NOMINAL: Final = R_NOMINAL
SIGMA: Final = NOMINAL * NORMAL_SIGMA     # tolerancia/3: los límites en ±3 sigmas
SPAN: Final = (9850.0, 10_150.0)
BINS: Final = 60
PLOT: Final = Plot(70.0, 30.0, 500.0, 250.0, SPAN, (0.0, 0.013))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(9850, 10_151, 50)), ticks((0.0, 0.004, 0.008, 0.012), 3),
               "resistencia (\N{OHM SIGN})", "densidad (por ohmio)")
    gen = rng()
    values = [gen.gauss(NOMINAL, SIGMA) for _ in range(SAMPLES)]
    density_histogram(PLOT, c, values, BINS, count_outside=True)
    pdf = partial(normal_pdf, mu=NOMINAL, sigma=SIGMA)
    low, high = NOMINAL * (1 - TOLERANCE), NOMINAL * (1 + TOLERANCE)
    for span in ((SPAN[0], low), (high, SPAN[1])):
        shade_under(PLOT, c, pdf, span, fill=YEL_BG)
    PLOT.function(c, pdf, color=INK)
    for x in (low, high):
        vline(PLOT, c, x, color=YEL, dashed=True)
    percent = decimal(100 * TOLERANCE)
    PLOT.note(c, high + 4, 0.0115, f"+{percent} %", color=MUTE)
    PLOT.note(c, low - 4, 0.0115, f"\N{MINUS SIGN}{percent} %", color=MUTE, anchor="end")
    return c.render()
