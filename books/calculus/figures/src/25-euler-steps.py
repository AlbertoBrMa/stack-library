"""Capítulo 25: la carga del RC exacta y con el método de Euler para dos pasos."""

import math
from typing import Final

from figures.calc_common import dot
from figures.calc_model_rc import V_SOURCE, rc_charge_from, rc_charging_rate
from figures.calc_vector import polyline
from figures.calc_vector_ode import euler
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 360.0
T_END: Final = 5.0
PLOT: Final = Plot(60.0, 30.0, 500.0, 260.0, (0.0, T_END), (0.0, 6.0))
STEPS: Final = ((0.75, YEL, "Euler, h = 0,75 s"), (0.25, BLUE, "Euler, h = 0,25 s"))
LABELS_AT: Final = ((0.1, 5.55), (1.35, 2.55))
FLOOR_SLACK: Final = 1e-9      # para que 5/0,25 cuente 20 pasos aunque el cociente salga 19,999…


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(6), unit="s"), ticks(range(7), unit="V"),
               "tiempo t (τ = 1 s)", "tensión v")
    PLOT.curve(c, [(0.0, V_SOURCE), (T_END, V_SOURCE)], color=MUTE, dashed=True)
    PLOT.function(c, lambda t: rc_charge_from(t, 0.0), color=INK)
    for h, color, _ in STEPS:
        points = euler(rc_charging_rate, 0.0, 0.0, h, math.floor(T_END / h + FLOOR_SLACK))
        polyline(c, PLOT, points, color=color)
        for t, v in points:
            dot(PLOT, c, t, v, color=color)
    for (_, color, text), (x, y) in zip(STEPS, LABELS_AT, strict=True):
        PLOT.label(c, x, y, text, color)
    PLOT.label(c, 2.2, 3.55, "exacta: 5·(1 \N{MINUS SIGN} e^(\N{MINUS SIGN}t))", INK)
    return c.render()
