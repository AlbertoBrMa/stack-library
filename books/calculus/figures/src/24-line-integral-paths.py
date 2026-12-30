"""Capítulo 24: el trabajo de F = (y², x) de A a B por la recta y por la parábola."""

from typing import Final

from figures.calc_common import dot
from figures.calc_vector import param_curve
from figures.em_fields import Grid, arrow_grid
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 520.0
HEIGHT: Final = 470.0
SPAN: Final = (0.0, 1.2)
PLOT: Final = Plot(60.0, 30.0, 400.0, 380.0, SPAN, SPAN)
ARROWS: Final = Grid(0.1, 1.1, 0.1, 1.1, 6, 6)
TANGENT_TS: Final = (0.25, 0.5, 0.75)
TANGENT_SCALE: Final = 0.16     # longitud de r'(t) en unidades de la gráfica, por unidad de |r'|


def field(x: float, y: float) -> tuple[float, float]:
    return y * y, x


def line(t: float) -> tuple[float, float]:
    return t, t


def parabola(t: float) -> tuple[float, float]:
    return t, t * t


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks((0, 0.5, 1)), ticks((0, 0.5, 1)), "x", "y", x_grid=True)
    arrow_grid(c, PLOT, field, ARROWS, color=BLUE, log=False)
    param_curve(c, PLOT, line, 0.0, 1.0, color=MUTE, width=2.5)
    param_curve(c, PLOT, parabola, 0.0, 1.0, color=YEL, width=2.5)
    for t in TANGENT_TS:
        x, y = parabola(t)
        tip = (x + TANGENT_SCALE, y + TANGENT_SCALE * 2 * t)
        c.arrow([PLOT.px(x, y), PLOT.px(*tip)], color=INK)
        dot(PLOT, c, x, y)
    dot(PLOT, c, 0.0, 0.0)
    PLOT.note(c, 0.03, 0.06, "A")
    PLOT.note(c, 0.94, 1.04, "B")
    PLOT.label(c, 0.18, 0.42, "recta: W = 5/6", MUTE)
    PLOT.label(c, 0.62, 0.2, "parábola: W = 13/15", YEL)
    PLOT.label(c, 0.83, 0.58, "r\N{PRIME}(t)", INK)
    return c.render()
