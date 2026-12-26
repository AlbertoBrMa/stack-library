"""Capítulo 2: densidad y tasa de fallos de la Weibull para tres formas β (η = 1)."""

import math

from figures.plot_axes import Plot, ticks
from figures.rel_stats import weibull_hazard
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

SHAPES = ((0.5, BLUE), (1.0, INK), (3.5, YEL))
XS = [k / 200 * 2.5 for k in range(1, 201)]
TOP_MAX, BOTTOM_MAX = 1.5, 4.0
X_TICKS = [(0.0, "0"), (0.5, "0,5 η"), (1.0, "η"), (1.5, "1,5 η"), (2.0, "2 η"), (2.5, "2,5 η")]


def density(t: float, beta: float) -> float:
    return float(beta * t ** (beta - 1) * math.exp(-(t**beta)))


def draw() -> str:
    c = Canvas(640, 560)
    top = Plot(90, 40, 500, 190, (0, 2.5), (0, 1.5))
    top.frame(c, X_TICKS, ticks([0, 0.5, 1, 1.5], 1), "tiempo", "densidad de fallos f(t)")
    bottom = Plot(90, 320, 500, 190, (0, 2.5), (0, 4))
    bottom.frame(c, X_TICKS, ticks([0, 1, 2, 3, 4]), "tiempo", "tasa de fallos h(t), en 1/η")
    for beta, color in SHAPES:
        top.curve(c, [(t, y) for t in XS if (y := density(t, beta)) <= TOP_MAX], color=color)
        rates = [(t, y) for t in XS if (y := weibull_hazard(t, beta, 1.0)) <= BOTTOM_MAX]
        bottom.curve(c, rates, color=color)
    for ax in (top, bottom):
        c.line([ax.px(1, ax.y_range[0]), ax.px(1, ax.y_range[1])], color=MUTE, dashed=True)
    top.label(c, 0.1, 1.38, "β = 0,5", BLUE)
    top.label(c, 1.9, 0.3, "β = 1", INK)
    top.label(c, 1.3, 1.2, "β = 3,5", YEL)
    top.label(c, 1.03, 0.12, "63,2 % fallados", MUTE)
    bottom.label(c, 1.6, 0.6, "β = 0,5: baja", BLUE)
    bottom.label(c, 1.6, 1.25, "β = 1: constante", INK)
    bottom.label(c, 0.6, 3.2, "β = 3,5: sube", YEL)
    return c.render()
