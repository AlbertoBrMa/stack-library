"""Capítulo 24: el campo H = (-y, x)/(x² + y²) y sus circulaciones alrededor del agujero y fuera."""

from typing import Final

from figures.calc_vector import loop_arrow
from figures.em_fields import Grid, arrow_grid
from figures.plot_axes import Plot, ticks
from figures.style import BG, BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 520.0
HEIGHT: Final = 480.0
SPAN: Final = (-2.5, 2.5)
PLOT: Final = Plot(60.0, 30.0, 400.0, 400.0, SPAN, SPAN)
ARROWS: Final = Grid(-2.25, 2.25, -2.25, 2.25, 10, 10)
HOLE_R: Final = 5.0
AROUND: Final = (0.0, 0.0, 1.0)         # centro y radio, en unidades de la gráfica
APART: Final = (1.7, -1.2, 0.5)
LOOP_START: Final = 20.0                # grados: dónde empieza la flecha del sentido de recorrido
LOOP_SWEEP: Final = 330.0


def field(x: float, y: float) -> tuple[float, float]:
    r2 = x * x + y * y
    return -y / r2, x / r2


def loop(c: Canvas, centre: tuple[float, float, float], color: str) -> None:
    x, y, r = centre
    px, py = PLOT.px(x, y)
    radius = r * PLOT.width / (SPAN[1] - SPAN[0])
    loop_arrow(c, px, py, radius, start=LOOP_START, sweep=LOOP_SWEEP, color=color, width=2.5)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(-2, 3)), ticks(range(-2, 3)), "x", "y", x_grid=True)
    arrow_grid(c, PLOT, field, ARROWS, color=BLUE)
    loop(c, AROUND, YEL)
    loop(c, APART, MUTE)
    c.circle(*PLOT.px(0.0, 0.0), HOLE_R, fill=BG, stroke=INK)
    PLOT.label(c, -0.95, 1.2, "circulación 2π", YEL)
    PLOT.label(c, 0.35, -1.95, "circulación 0", MUTE)
    return c.render()
