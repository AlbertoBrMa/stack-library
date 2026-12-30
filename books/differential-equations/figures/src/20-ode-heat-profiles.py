"""Capítulo 20: la aleta a 60 K que se enfría por los dos extremos, perfiles en varios instantes."""

from functools import partial
from typing import Final

from figures.ode_pde_model import LENGTH, U0, cooling_series
from figures.ode_pde_plot import MM, flank_point, profile
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
PLOT: Final = Plot(56.0, 28.0, 470.0, 240.0, (0.0, LENGTH / MM), (0.0, 70.0))
TIMES: Final = (0.5, 2.0, 5.0, 10.0, 20.0)
FLANK: Final = 0.8
START_LABEL: Final = (40.0, 64.0)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 101, 20)), ticks(range(0, 61, 10)), "x (mm)",
               "temperatura sobre los bloques (K)")
    start = [(0.0, 0.0), (0.0, U0), (LENGTH / MM, U0), (LENGTH / MM, 0.0)]
    PLOT.curve(c, start, color=INK)
    PLOT.label(c, *START_LABEL, "t = 0")
    for t in TIMES:
        points = profile(partial(cooling_series, t=t))
        PLOT.curve(c, points, color=BLUE)
        PLOT.label(c, *flank_point(points, FLANK), f"{t:g} s".replace(".", ","), color=BLUE)
    return c.render()
