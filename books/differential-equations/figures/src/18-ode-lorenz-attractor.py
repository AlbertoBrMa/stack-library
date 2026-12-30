"""Capítulo 18: el atractor de Lorenz proyectado en el plano (x, z), de t = 0 a 50.

La trayectoria sale de (1, 1, 1) con RK4 y h = 0,01; los tres equilibrios (el origen y C±,
todos inestables) van marcados con círculos huecos.
"""

import math
from typing import Final

from figures.ode_model_ref import LORENZ_BETA, LORENZ_RHO
from figures.ode_num_chaos import lorenz_run
from figures.ode_plot import equilibrium
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, THIN
from figures.svg import Canvas

STEPS: Final = 5000
PLOT: Final = Plot(70.0, 30.0, 440.0, 330.0, (-22.0, 22.0), (0.0, 50.0))
EQ_X: Final = math.sqrt(LORENZ_BETA * (LORENZ_RHO - 1))    # raíz exacta en IEEE 754


def draw() -> str:
    c = Canvas(560, 420)
    PLOT.frame(c, ticks([-20.0, -10.0, 0.0, 10.0, 20.0]),
               ticks([0.0, 10.0, 20.0, 30.0, 40.0, 50.0]),
               "x", "z", x_grid=True)
    PLOT.curve(c, [(s[0], s[2]) for s in lorenz_run(steps=STEPS)], color=BLUE, width=THIN)
    for point in ((0.0, 0.0), (EQ_X, LORENZ_RHO - 1), (-EQ_X, LORENZ_RHO - 1)):
        equilibrium(c, PLOT, point, stable=False, color=INK)
    PLOT.label(c, EQ_X + 0.8, LORENZ_RHO - 1 + 2.5, "C+")
    PLOT.label(c, -EQ_X + 0.8, LORENZ_RHO - 1 + 2.5, "C\N{MINUS SIGN}")
    PLOT.label(c, 0.8, 2.5, "origen")
    return c.render()
