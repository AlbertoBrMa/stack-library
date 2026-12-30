"""Capítulo 13: la recta de mínimos cuadrados de cuatro puntos y sus residuos."""

from typing import Final

from figures.calc_common import dots
from figures.la_space_model import LINE_T, LINE_Y, poly_fit, poly_value
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

LABEL_DX: Final = 0.08
EQUATION_AT: Final = (1.9, 2.4)


def draw() -> str:
    c = Canvas(460, 330)
    ax = Plot(60, 30, 370, 240, (-0.3, 3.4), (0.0, 6.0))
    ax.frame(c, ticks((0, 1, 2, 3)), ticks((0, 2, 4, 6)), "t", "y")
    coef = poly_fit(LINE_T, LINE_Y, 1)
    ax.function(c, lambda t: poly_value(coef, t), color=BLUE)
    for t, y in zip(LINE_T, LINE_Y, strict=True):
        fit = poly_value(coef, t)
        ax.curve(c, [(t, y), (t, fit)], color=YEL)
        ax.note(c, t + LABEL_DX, (y + fit) / 2, decimal(round(y - fit, 2)), color=YEL)
    dots(ax, c, list(zip(LINE_T, LINE_Y, strict=True)))
    text = f"y = {decimal(round(coef[0], 2))} + {decimal(round(coef[1], 2))}·t"
    ax.label(c, *EQUATION_AT, text, BLUE)
    return c.render()
