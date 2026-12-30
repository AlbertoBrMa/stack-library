"""Capítulo 15: las colas de 1/x y de 1/x² desde x = 1."""

from figures.calc_common import SHADE_OPACITY, shade_under
from figures.inst_plot import fill_area
from figures.plot_axes import Plot, sample, ticks
from figures.style import BLUE, BLUE_BG, YEL, YEL_BG
from figures.svg import Canvas

X_END = 10.0
STEPS = 200


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(80, 40, 520, 220, (0, X_END), (0, 1.1))
    ax.frame(c, ticks([0, 1, 2, 4, 6, 8, 10]), ticks([0, 0.2, 0.5, 1]), "x", "y")
    inverse = sample(lambda x: 1 / x, 1, X_END, STEPS)
    square = shade_under(ax, c, lambda x: 1 / x**2, (1, X_END), fill=BLUE_BG, opacity=SHADE_OPACITY)
    fill_area(c, ax, inverse, square, fill=YEL_BG, opacity=0.6)
    ax.curve(c, inverse, color=YEL)
    ax.curve(c, square, color=BLUE)
    ax.label(c, 3.2, 0.62, "área bajo 1/x hasta T: ln T, sin límite", YEL)
    ax.label(c, 1.9, 0.08, "área bajo 1/x² hasta ∞: 1", BLUE)
    ax.label(c, 5.2, 0.27, "y = 1/x", YEL)
    ax.label(c, 2.6, 0.27, "y = 1/x²", BLUE)
    return c.render()
