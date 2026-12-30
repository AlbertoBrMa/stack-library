"""Capítulo 4: la Poisson de media 8 frente a binomiales de la misma media."""

from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.prob_basic_model import binomial, poisson
from figures.prob_plot import pmf
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 340.0
MEAN: Final = 8
K_MAX: Final = 20
TRIALS: Final = ((10, YEL), (40, INK))
PLOT: Final = Plot(60.0, 30.0, 510.0, 250.0, (-0.8, K_MAX + 0.8), (0.0, 0.32))
LEGEND_AT: Final = (390.0, 50.0)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, K_MAX + 1, 2)), ticks((0.0, 0.08, 0.16, 0.24, 0.32), 2),
               "número de sucesos k", "P(X = k)")
    ks = range(K_MAX + 1)
    pmf(c, PLOT, [(k, poisson(MEAN, k)) for k in ks], color=BLUE)
    rows = [("Poisson, \N{GREEK SMALL LETTER LAMDA} = 8", BLUE)]
    for n, color in TRIALS:
        points = [(float(k), binomial(n, MEAN / n, k)) for k in ks if k <= n]
        PLOT.curve(c, points, color=color)
        dots(PLOT, c, points, color=color)
        rows.append((f"binomial, n = {n}", color))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
