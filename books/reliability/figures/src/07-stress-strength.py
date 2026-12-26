"""Capítulo 7: interferencia esfuerzo-resistencia, con y sin margen."""

from statistics import NormalDist

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

STRENGTH = NormalDist(60, 5)
STRESS = NormalDist(40, 4)
DERATED = NormalDist(30, 3)


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(60, 40, 540, 240, (10, 85), (0, 0.15))
    ax.frame(c, ticks(range(10, 90, 10), unit="V"), [], "tensión", "probabilidad (densidad)")
    ax.function(c, DERATED.pdf, color=YEL, dashed=True)
    ax.function(c, STRESS.pdf, color=INK)
    ax.function(c, STRENGTH.pdf, color=BLUE)
    ax.label(c, 13, 0.135, "esfuerzo con margen", YEL)
    ax.label(c, 30, 0.105, "esfuerzo", INK)
    ax.label(c, 63, 0.085, "resistencia de las piezas", BLUE)
    ax.label(c, 66, 0.03, "solape: fallos", INK)
    c.arrow([ax.px(66, 0.03), ax.px(50.5, 0.006)], color=INK)
    return c.render()
