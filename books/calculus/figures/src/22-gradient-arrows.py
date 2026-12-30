"""Capítulo 22: el gradiente de la temperatura de la placa, perpendicular a las isotermas."""

import math
from typing import Final

from figures.calc_common import dot
from figures.calc_multi_model import PLATE_POINT, temperature, temperature_gradient
from figures.em_fields import Grid, contour, draw_contour
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 340.0
PLOT: Final = Plot(50.0, 24.0, 480.0, 256.0, (-3.0, 3.0), (-2.4, 2.4))
CONTOURS: Final = Grid(-3.0, 3.0, -2.4, 2.4, 121, 97)
ARROWS: Final = Grid(-2.75, 2.75, -2.1, 2.1, 12, 10)
LEVELS: Final = (30, 35, 40, 45, 50, 55, 60)
PX_PER_DEGREE: Final = 1.6      # px de flecha por cada °C/cm de gradiente
SHORTEST_PX: Final = 10.0       # más cortas, la punta se come la flecha: no se dibujan
HIGHLIGHT_PX: Final = 1.6       # escala de la flecha del punto, igual que las demás
THICK: Final = 2.5


def arrow_at(c: Canvas, x: float, y: float, *, color: str = INK, width: float = 1.5) -> None:
    gx, gy = temperature_gradient(x, y)
    length = math.hypot(gx, gy) * PX_PER_DEGREE
    if length < SHORTEST_PX:
        return
    px, py = PLOT.px(x, y)
    c.arrow([(px, py), (px + gx * PX_PER_DEGREE, py - gy * PX_PER_DEGREE)], color=color,
            width=width)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(-3, 4)), ticks((-2, -1, 0, 1, 2)), "x (cm)", "y (cm)")
    for level in LEVELS:
        draw_contour(c, PLOT, contour(temperature, CONTOURS, level), color=BLUE)
    for x in ARROWS.xs():
        for y in ARROWS.ys():
            arrow_at(c, x, y)
    arrow_at(c, *PLATE_POINT, color=YEL, width=THICK)
    dot(PLOT, c, *PLATE_POINT, color=YEL)
    return c.render()
