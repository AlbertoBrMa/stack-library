"""Capítulo 21: isotermas de la placa cada 5 °C, con el punto de las derivadas parciales."""

from typing import Final

from figures.calc_common import dot
from figures.calc_multi_model import PLATE_POINT as POINT
from figures.calc_multi_model import isotherm_axes, temperature
from figures.em_fields import Grid, contour, draw_contour
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, SMALL_SIZE
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
HEIGHT: Final = 340.0
X_SPAN: Final = (-3.0, 3.0)
Y_SPAN: Final = (-2.4, 2.4)
PLOT: Final = Plot(50.0, 24.0, 480.0, 256.0, X_SPAN, Y_SPAN)
GRID: Final = Grid(-3.0, 3.0, -2.4, 2.4, 121, 97)
LEVELS: Final = (30, 35, 40, 45, 50, 55, 60)
LABEL_W: Final = 24.0
LABEL_H: Final = 14.0
LABEL_STYLE: Final = TextStyle(size=SMALL_SIZE, color=BLUE)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(-3, 4)), ticks((-2, -1, 0, 1, 2)), "x (cm)", "y (cm)",
               x_grid=True)
    for level in LEVELS:
        draw_contour(c, PLOT, contour(temperature, GRID, level), color=BLUE)
    for level in LEVELS:
        x, y = PLOT.px(0.0, isotherm_axes(level)[1])
        c.backdrop(x - LABEL_W / 2, y - LABEL_H / 2, LABEL_W, LABEL_H, radius=3)
        c.text(x, y, f"{level}", LABEL_STYLE)
    dot(PLOT, c, *POINT, color=INK)
    return c.render()
