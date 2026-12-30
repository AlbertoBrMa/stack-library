"""Capítulo 15: 1/√x y 1/x cerca de x = 0."""

import math

from figures.calc_common import SHADE_OPACITY, shade_under
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, YEL
from figures.svg import Canvas

Y_TOP = 10.0
STEPS = 600


def geometric(lo: float, hi: float, count: int) -> list[float]:
    """Puntos más juntos cerca de lo, para seguir bien la subida de las curvas."""
    ratio = (hi / lo) ** (1 / count)
    return [lo * ratio**k for k in range(count + 1)]


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(80, 40, 520, 220, (0, 1), (0, Y_TOP))
    ax.frame(c, ticks([0, 0.25, 0.5, 0.75, 1]), ticks([0, 1, 5, 10]), "x", "y")
    shade_under(ax, c, lambda x: 1 / math.sqrt(x), (1 / Y_TOP**2, 1), fill=BLUE_BG,
                opacity=SHADE_OPACITY)
    ax.function(c, lambda x: 1 / x, geometric(1 / Y_TOP, 1, STEPS), color=YEL)
    ax.function(c, lambda x: 1 / math.sqrt(x), geometric(1 / Y_TOP**2, 1, STEPS), color=BLUE)
    ax.label(c, 0.3, 4.2, "área bajo 1/√x de 0 a 1: 2", BLUE)
    ax.label(c, 0.12, 8.2, "y = 1/x: área \N{MINUS SIGN}ln ε, sin límite", YEL)
    ax.label(c, 0.62, 1.75, "y = 1/√x", BLUE)
    return c.render()
