"""Capítulo 6: e^x y ln x son simétricas respecto de y = x, y sus pendientes son inversas."""

import math

from figures.calc_common import dot, straight
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

SPAN = (-1.5, 4.5)
SIDE = 330.0                     # px: la misma escala en los dos ejes, para que la simetría se vea
EXP_TOP = math.log(SPAN[1])
LOG_START = math.exp(SPAN[0])
STEPS = 300


def draw() -> str:
    c = Canvas(470, 430)
    ax = Plot(80, 40, SIDE, SIDE, SPAN, SPAN)
    marks = ticks(range(-1, 5))
    ax.frame(c, marks, marks, "x", "y", x_grid=True)
    straight(ax, c, (0.0, 0.0), 1.0, SPAN, color=MUTE, dashed=True)
    ax.function(c, math.exp, spaced(SPAN[0], EXP_TOP, STEPS), color=BLUE)
    ax.function(c, math.log, spaced(LOG_START, SPAN[1], STEPS), color=YEL)
    straight(ax, c, (1.0, math.e), math.e, (0.35, 1.6), color=BLUE)
    straight(ax, c, (math.e, 1.0), 1 / math.e, (0.9, 4.4), color=YEL)
    dot(ax, c, 1.0, math.e, color=BLUE)
    dot(ax, c, math.e, 1.0, color=YEL)
    ax.label(c, -1.4, 4.1, "eˣ: pendiente e en (1, e)", BLUE)
    ax.label(c, 1.7, -0.6, "ln x: pendiente 1/e en (e, 1)", YEL)
    ax.label(c, 3.2, 3.75, "y = x", MUTE)
    return c.render()
