"""Capítulo 2: soluciones de y' = y², que se van a infinito en t = 1/y0."""

from typing import Final

from figures.ode_plot import trajectory
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 360.0
T_END: Final = 2.5
Y_TOP: Final = 10.0
PLOT: Final = Plot(60.0, 30.0, 500.0, 260.0, (0.0, T_END), (0.0, Y_TOP))
STARTS: Final = ((2.0, YEL), (1.0, BLUE), (0.5, INK))
STEPS: Final = 400
CURVE_W: Final = 2.5


def branch(y0: float) -> list[tuple[float, float]]:
    """Puntos de 1/(1/y0 - t) hasta donde sale por arriba de la gráfica."""
    wall = 1 / y0
    exit_t = wall - 1 / Y_TOP
    return [(t, 1 / (1 / y0 - t)) for t in spaced(0.0, exit_t, STEPS)]


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks((0.0, 0.5, 1.0, 1.5, 2.0, 2.5)), ticks(range(0, 11, 2)), "t", "y")
    for y0, color in STARTS:
        wall = 1 / y0
        trajectory(c, PLOT, [(wall, 0.0), (wall, Y_TOP)], color=MUTE, dashed=True)
        trajectory(c, PLOT, branch(y0), color=color, width=CURVE_W)
        PLOT.label(c, wall + 0.03, 9.0, f"t = {decimal(wall)}", color)
    return c.render()
