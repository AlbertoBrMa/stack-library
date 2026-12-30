"""Capítulo 22: el reparto de mínimas pérdidas, donde la restricción toca una curva de nivel."""

from typing import Final

from figures.calc_common import dot
from figures.calc_multi_model import I_TOTAL, R1, R2, best_split, losses
from figures.em_fields import Grid, contour, draw_contour
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

SIZE: Final = 400.0
PLOT: Final = Plot(60.0, 30.0, 310.0, 310.0, (0.0, 1.05), (0.0, 1.05))
GRID: Final = Grid(0.0, 1.05, 0.0, 1.05, 106, 106)
LEVELS: Final = (0.4, 0.8, 1.6, 2.0, 2.4)
ARROW_SCALE: Final = 0.09     # A de flecha por cada W/A de gradiente


def gradient_arrow(c: Canvas, vector: tuple[float, float], color: str) -> None:
    i1, i2 = best_split()
    tip = (i1 + vector[0] * ARROW_SCALE, i2 + vector[1] * ARROW_SCALE)
    c.arrow([PLOT.px(i1, i2), PLOT.px(*tip)], color=color)


def draw() -> str:
    c = Canvas(SIZE, SIZE)
    PLOT.frame(c, ticks((0, 0.2, 0.4, 0.6, 0.8, 1)), ticks((0.2, 0.4, 0.6, 0.8, 1)),
               "I1 (A)", "I2 (A)")
    for level in LEVELS:
        draw_contour(c, PLOT, contour(losses, GRID, level), color=MUTE)
    i1, i2 = best_split()
    draw_contour(c, PLOT, contour(losses, GRID, losses(i1, i2)), color=INK)
    c.line([PLOT.px(I_TOTAL, 0.0), PLOT.px(0.0, I_TOTAL)], color=BLUE)
    PLOT.label(c, 0.08, 0.98, "I1 + I2 = 1 A", BLUE)
    PLOT.label(c, 0.775, 0.04, "1,2 W", INK)
    gradient_arrow(c, (2 * R1 * i1, 2 * R2 * i2), INK)
    gradient_arrow(c, (1.0, 1.0), BLUE)
    dot(PLOT, c, i1, i2, color=INK)
    return c.render()
