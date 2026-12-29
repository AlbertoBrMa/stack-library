"""Capítulo 7: equipotenciales y líneas de campo de un dipolo."""

import math
from dataclasses import replace
from typing import Final

from figures.em_electro import Seeds, Tracing, draw_seeded, either, near, outside
from figures.em_fields import Grid, charge, contour, draw_contour
from figures.em_model_constants import K_COULOMB
from figures.em_model_electro import Charge, point_field, point_potential
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 400.0
PLOT: Final = Plot(0, 0, WIDTH, HEIGHT, (-3.0, 3.0), (-2.0, 2.0))
Q: Final = 1.0 / K_COULOMB                 # kq = 1: el potencial sale en «unidades de kq»
CHARGES: Final = [Charge(Q, 1.0, 0.0), Charge(-Q, -1.0, 0.0)]
LEVELS: Final = [0.15, 0.3, 0.5, 0.8, 1.3, 2.5]
GRID: Final = Grid(-3.0, 3.0, -2.0, 2.0, 150, 100)
LINES: Final = 14
STOP_R: Final = 0.08
TRACING: Final = Tracing(step=0.02, steps=700, color=BLUE)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    potential = point_potential(CHARGES)
    for level in LEVELS:
        for sign in (1, -1):
            draw_contour(c, PLOT, contour(potential, GRID, sign * level), color=MUTE)
    c.line([PLOT.px(0, -2.0), PLOT.px(0, 2.0)], color=MUTE, dashed=True)
    field = point_field(CHARGES)
    plus, minus = (CHARGES[0].x, 0.0), (CHARGES[1].x, 0.0)
    half = math.pi / LINES
    draw_seeded(c, PLOT, field, Seeds(*plus, 0.1, LINES, phase=half), TRACING,
                either(outside(PLOT), near([minus], STOP_R)))
    back = replace(TRACING, step=-TRACING.step)
    draw_seeded(c, PLOT, field, Seeds(*minus, 0.1, LINES, phase=half), back,
                either(outside(PLOT), near([plus], STOP_R)),
                keep=lambda line: math.dist(line[-1], plus) > 2 * STOP_R)
    for ch in CHARGES:
        charge(c, PLOT, ch.x, ch.y, ch.q > 0)
    return c.render()
