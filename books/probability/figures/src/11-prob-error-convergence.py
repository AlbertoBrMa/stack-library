"""Capítulo 11: error típico del Monte Carlo directo y antitético, y error de Halton, frente a N."""

import math
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.plot_axes import Plot
from figures.prob_limit_mc import antithetic_stderr, halton_error, plain_stderr
from figures.prob_plot import rng
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

POWERS: Final = range(8, 19)
LOG2: Final = math.log10(2)
Y_FLOOR, Y_CEIL = -6, -1


def at(n: int, error: float) -> tuple[float, float]:
    return exponent(n), exponent(error)


def draw() -> str:
    ns = [2**p for p in POWERS]
    azar = rng()
    plain = [at(n, plain_stderr(n, azar)) for n in ns]
    anti = [at(n, antithetic_stderr(n, azar)) for n in ns]
    halton = [at(n, halton_error(n)) for n in ns]
    c = Canvas(640, 380)
    x_lo, x_hi = POWERS[0] * LOG2, POWERS[-1] * LOG2
    ax = Plot(80, 30, 520, 270, (x_lo, x_hi), (Y_FLOOR, Y_CEIL))
    ax.frame(c, decade_ticks(range(3, 6)), decade_ticks(range(Y_FLOOR, Y_CEIL + 1)),
             "evaluaciones de f (escala logarítmica)", "error")
    dots(ax, c, plain, color=MUTE, joined=True)
    dots(ax, c, anti, color=BLUE, joined=True)
    dots(ax, c, halton, color=YEL, joined=True)
    legend(c, 110, 200, [
        ("error típico del Monte Carlo directo", MUTE),
        ("error típico con variables antitéticas", BLUE),
        ("error real del cuasi Monte Carlo (Halton)", YEL),
    ], backdrop=True)
    return c.render()
