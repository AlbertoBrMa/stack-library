"""Capítulo 20: la aleta con la base a 60 K sobre el aire desde t = 0, perfiles y estacionario."""

from functools import partial
from typing import Final

from figures.ode_pde_model import LENGTH, THETA_BASE, fin_steady, fin_transient
from figures.ode_pde_plot import MM, profile
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
PLOT: Final = Plot(56.0, 28.0, 400.0, 240.0, (0.0, LENGTH / MM), (0.0, THETA_BASE + 6))
TIMES: Final = (5.0, 15.0, 30.0, 60.0, 120.0)
LABEL_DX: Final = 1.0
STEADY_LIFT: Final = 3.0


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 101, 20)), ticks(range(0, 61, 10)), "x (mm)",
               "temperatura sobre el aire (K)")
    steady_points = profile(fin_steady)
    PLOT.curve(c, steady_points, color=INK, dashed=True)
    PLOT.label(c, LENGTH / MM + LABEL_DX, steady_points[-1][1] + STEADY_LIFT, "estacionario")
    for t in TIMES:
        points = profile(partial(fin_transient, t=t))
        PLOT.curve(c, points, color=BLUE)
        PLOT.label(c, LENGTH / MM + LABEL_DX, points[-1][1], f"{t:g} s", color=BLUE)
    return c.render()
