"""Capítulo 17: direcciones principales de la hessiana de la placa en (1,2; -0,6)."""

from typing import Final

from figures.calc_common import dot
from figures.calc_multi_model import PLATE_POINT as POINT
from figures.calc_multi_model import temperature
from figures.em_fields import Grid, contour, draw_contour
from figures.la_eig_model import plate_hessian, symmetric_pairs
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
HEIGHT: Final = 340.0
PLOT: Final = Plot(50.0, 24.0, 480.0, 256.0, (-3.0, 3.0), (-2.4, 2.4))
GRID: Final = Grid(-3.0, 3.0, -2.4, 2.4, 121, 97)
LEVELS: Final = (30, 35, 40, 45, 50, 55, 60)
ARROW: Final = 0.9          # cm de cada flecha
TEXT_GAP: Final = 0.12      # cm más allá de la punta


def _arrow(c: Canvas, direction: tuple[float, float], color: str, curvature: float) -> None:
    tip = (POINT[0] + ARROW * direction[0], POINT[1] + ARROW * direction[1])
    c.arrow([PLOT.px(*POINT), PLOT.px(*tip)], color=color)
    sign = "+" if curvature > 0 else ""
    at = PLOT.px(tip[0] + TEXT_GAP * direction[0], tip[1] + TEXT_GAP * direction[1])
    c.text(*at, f"{sign}{decimal(round(curvature, 2), 2)}",
           TextStyle(size=SMALL_SIZE, color=color, anchor="middle"))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(-3, 4)), ticks((-2, -1, 0, 1, 2)), "x (cm)", "y (cm)",
               x_grid=True)
    for level in LEVELS:
        draw_contour(c, PLOT, contour(temperature, GRID, level), color=BLUE)
    c.line([PLOT.px(0.0, 0.0), PLOT.px(*POINT)], color=MUTE, width=THIN, dashed=True)
    (positive, along_radius), (negative, along_isotherm) = symmetric_pairs(plate_hessian(*POINT))
    _arrow(c, (-along_radius[0], -along_radius[1]), YEL, positive)
    _arrow(c, (-along_isotherm[0], -along_isotherm[1]), INK, negative)
    dot(PLOT, c, *POINT, color=INK)
    return c.render()
