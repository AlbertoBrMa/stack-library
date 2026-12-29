"""Capítulo 9: la caja con la tapa a 1 V, resuelta por SOR: equipotenciales y campo."""

from figures.em_fields import Grid, arrow_grid
from figures.em_laplace import equipotentials
from figures.em_model_laplace import CENTER_EXACT, LID_VOLTS, box_solution
from figures.plot_axes import Plot, decimal
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, STROKE
from figures.svg import Canvas, TextStyle

INTERVALS = 40
TOL = 1e-7
SOR_SWEEPS = 123            # las que pide hoy TOL, fijas para que no dependan de la libm
PLOT = Plot(110, 50, 320, 320, (0.0, 1.0), (0.0, 1.0))
LEVELS = tuple(k / 10 for k in range(1, 10))
CONTOUR_GRID = Grid(0.0, 1.0, 0.0, 1.0, 81, 81)
ARROWS = Grid(0.1, 0.9, 0.1, 0.9, 7, 7)
LID_WIDTH = 4.0
CENTRE_R = 3.5
LABEL_LEVELS = (0.1, 0.5, 0.9)
LABEL_X = 0.55
SCAN = 400                    # puntos del eje vertical donde se busca cada nivel


def walls(c: Canvas) -> None:
    corners = [PLOT.px(0, 1), PLOT.px(0, 0), PLOT.px(1, 0), PLOT.px(1, 1)]
    c.line(corners, color=INK, width=STROKE * 2)
    c.line([PLOT.px(0.01, 1), PLOT.px(0.99, 1)], color=BLUE, width=LID_WIDTH)
    c.text(PLOT.x(0.5), PLOT.top - 18, f"tapa a {LID_VOLTS:.0f} V", TextStyle(color=BLUE))
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    c.text(PLOT.x(0.5), PLOT.bottom + 18, "0 V", small)
    c.text(PLOT.left - 22, PLOT.y(0.5), "0 V", small)
    c.text(PLOT.right + 22, PLOT.y(0.5), "0 V", small)


def draw() -> str:
    c = Canvas(540, 400)
    sol = box_solution(INTERVALS, TOL, SOR_SWEEPS)
    equipotentials(c, PLOT, sol.at, CONTOUR_GRID, LEVELS)
    equipotentials(c, PLOT, sol.at, CONTOUR_GRID, (CENTER_EXACT,), color=INK, dashed=True)
    arrow_grid(c, PLOT, sol.field, ARROWS, log=False)
    walls(c)
    c.circle(*PLOT.px(0.5, 0.5), CENTRE_R, fill=INK)
    PLOT.label(c, 0.52, 0.45, "centro: 0,25 V")
    for level in LABEL_LEVELS:
        y = next(k / SCAN for k in range(SCAN) if sol.at(LABEL_X, k / SCAN) >= level)
        PLOT.label(c, LABEL_X, y, f"{decimal(level, 1)} V", color=MUTE)
    return c.render()
