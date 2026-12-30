"""Capítulo 10: distancia de Kolmogórov a la normal frente a n, para tres sumandos."""

import math
from collections.abc import Callable
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.plot_axes import Plot, spaced
from figures.prob_limit_clt import bernoulli_distance, exponential_distance, uniform_distance
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

NS: Final = (1, 2, 4, 10, 30, 100)
UNIFORM_NS: Final = (1, 2, 4, 10, 30)
BERRY_ESSEEN_C: Final = 0.4748          # Shevtsova (2011), variables i.i.d.
EXP_RHO3: Final = 12 / math.e - 2       # E|X - 1|³ de la exponencial de media 1
Y_FLOOR, Y_CEIL = -4, 0


def series(distance: Callable[[int], float], ns: tuple[int, ...]) -> list[tuple[float, float]]:
    return [(exponent(n), exponent(distance(n))) for n in ns]


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 30, 520, 270, (0.0, 2.0), (Y_FLOOR, Y_CEIL))
    ax.frame(c, decade_ticks(range(3)), decade_ticks(range(Y_FLOOR, Y_CEIL + 1)),
             "n (escala logarítmica)", "distancia de Kolmogórov")
    bound = [(exponent(n), exponent(BERRY_ESSEEN_C * EXP_RHO3 / math.sqrt(n)))
             for n in (10**e for e in spaced(0.2, 2.0, 50))]
    ax.curve(c, bound, color=MUTE, dashed=True)
    dots(ax, c, series(bernoulli_distance, NS), color=YEL, joined=True)
    dots(ax, c, series(exponential_distance, NS), color=BLUE, joined=True)
    dots(ax, c, series(uniform_distance, UNIFORM_NS), color=INK, joined=True)
    legend(c, 110, 200, [
        ("Bernoulli, p = 1/2", YEL),
        ("exponencial", BLUE),
        ("uniforme", INK),
        ("cota de Berry-Esseen (exponencial)", MUTE),
    ], backdrop=True)
    return c.render()
