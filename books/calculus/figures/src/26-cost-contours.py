"""Capítulo 26: curvas de nivel del coste con los caminos del descenso y de Gauss-Newton."""

from typing import Final

from figures.calc_common import dot
from figures.calc_vector import polyline
from figures.calc_vector_fit import cost, descent_path, gauss_newton_path, measurements
from figures.em_fields import Grid, contour, draw_contour
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 460.0
V_SPAN: Final = (3.8, 5.8)
TAU_SPAN: Final = (0.4, 1.6)
PLOT: Final = Plot(70.0, 30.0, 490.0, 360.0, V_SPAN, TAU_SPAN)
GRID: Final = Grid(V_SPAN[0], V_SPAN[1], TAU_SPAN[0], TAU_SPAN[1], 161, 121)
LEVELS: Final = (0.004, 0.01, 0.03, 0.1, 0.3)
START: Final = (4.0, 0.5)
STEP: Final = 0.3
DESCENT_SHOWN: Final = 60       # iteraciones del descenso que se dibujan
GN_ITERATIONS: Final = 4        # después, los pasos de Gauss-Newton ya no se ven


def draw() -> str:
    data = measurements()
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks((4.0, 4.5, 5.0, 5.5), 1, unit="V"), ticks((0.5, 1.0, 1.5), 1, unit="s"),
               "tensión final V", "constante de tiempo τ", x_grid=True)
    for level in LEVELS:
        draw_contour(c, PLOT, contour(lambda v, t: cost(v, t, data), GRID, level), color=MUTE)
    descent = descent_path(data, START, STEP, DESCENT_SHOWN)
    polyline(c, PLOT, descent, color=BLUE, dots=True)
    newton = gauss_newton_path(data, START, GN_ITERATIONS)
    polyline(c, PLOT, newton, color=YEL, dots=True)
    dot(PLOT, c, *newton[-1], color=INK, r=5.0)
    PLOT.label(c, 4.05, 0.43, "inicio (4; 0,5)", INK)
    PLOT.label(c, 4.6, 0.62, "descenso de gradiente, paso 0,3", BLUE)
    PLOT.label(c, 3.85, 1.0, "Gauss-Newton", YEL)
    PLOT.label(c, 5.08, 1.12, "mínimo", INK)
    return c.render()
