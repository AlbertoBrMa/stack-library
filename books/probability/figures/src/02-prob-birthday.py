"""Capítulo 2: el problema del cumpleaños, exacto y con su aproximación exponencial."""

import math
from fractions import Fraction
from typing import Final

from figures.calc_common import dot
from figures.calc_labels import legend
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, STROKE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 340.0
DAYS: Final = 365
N_MAX: Final = 80
MARKED: Final = 23
PLOT: Final = Plot(60.0, 30.0, 510.0, 250.0, (0.0, N_MAX), (0.0, 1.0))
LEGEND_AT: Final = (330.0, 200.0)
CURVE_W: Final = 2.0


def exact(n: int) -> float:
    return float(1 - Fraction(math.perm(DAYS, n), DAYS**n))


def approx(n: int) -> float:
    return steady(-math.expm1(-n * (n - 1) / (2 * DAYS)))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, N_MAX + 1, 10)), ticks((0.0, 0.25, 0.5, 0.75, 1.0), 2),
               "número de personas n", "P(alguna coincidencia)")
    PLOT.curve(c, [(0.0, 0.5), (N_MAX, 0.5)], color=MUTE, width=1.0)
    ns = range(N_MAX + 1)
    PLOT.curve(c, [(n, exact(n)) for n in ns], color=BLUE, width=CURVE_W)
    PLOT.curve(c, [(n, approx(n)) for n in ns], color=YEL, dashed=True, width=STROKE)
    p23 = exact(MARKED)
    PLOT.curve(c, [(MARKED, 0.0), (MARKED, p23), (0.0, p23)], color=INK, dashed=True,
               width=1.0)
    dot(PLOT, c, MARKED, p23, color=BLUE)
    PLOT.label(c, MARKED + 1, p23 - 0.06, f"n = {MARKED}: {decimal(round(p23, 3))}")
    minus = "\N{MINUS SIGN}"
    legend(c, *LEGEND_AT, [(f"exacta: 1 {minus} V(365, n)/365\u207f", BLUE),
                           (f"aproximación: 1 {minus} e^({minus}n(n{minus}1)/730)", YEL)],
           backdrop=True)
    return c.render()
