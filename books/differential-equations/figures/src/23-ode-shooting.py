"""Capítulo 23: el disparo en la aleta con la punta al aire, dos tiros de prueba y la secante."""

from functools import partial
from typing import Final

from figures.ode_pde_bvp_model import robin_slope, shot_profile
from figures.ode_pde_model import LENGTH
from figures.ode_pde_plot import MM, profile
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
Y_TOP: Final = 80.0
PLOT: Final = Plot(56.0, 28.0, 380.0, 240.0, (0.0, LENGTH / MM), (0.0, Y_TOP))
TRIALS: Final = ((0.0, MUTE), (-100.0, YEL))
LABEL_DX: Final = 1.0
NOTE_X: Final = 4.0
NOTE_Y: Final = 20.0


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 101, 20)), ticks(range(0, 81, 10)), "x (mm)",
               "temperatura sobre el aire (K)")
    for slope, color in TRIALS:
        points = profile(partial(shot_profile, slope=slope))
        PLOT.curve(c, points, color=color, dashed=True)
        PLOT.label(c, LENGTH / MM + LABEL_DX, points[-1][1], f"s = {decimal(slope, 0)} K/m",
                   color=color)
    best = robin_slope()
    points = profile(partial(shot_profile, slope=best))
    PLOT.curve(c, points, color=BLUE)
    PLOT.label(c, LENGTH / MM + LABEL_DX, points[-1][1], f"s = {decimal(best, 1)} K/m",
               color=BLUE)
    PLOT.label(c, NOTE_X, NOTE_Y, "residuo lineal en s: la secante acierta a la primera",
               color=MUTE)
    return c.render()
