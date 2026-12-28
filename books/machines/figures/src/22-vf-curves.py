"""Capítulo 22: curvas par-velocidad del motor de referencia con una ley V/f pura."""

import math

from figures.mach_drives import torque_curve
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

V_RATED = 400 / math.sqrt(3)
F_RATED = 50
FREQS = (50, 25, 10, 5)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(70, 40, 530, 280, (0, 1600), (0, 90))
    ax.frame(c, ticks(range(0, 1601, 200)), ticks(range(0, 91, 15)),
             "velocidad (rpm)", "par (N·m)")
    ax.function(c, lambda _n: 27.7, color=MUTE, dashed=True)
    ax.label(c, 400, 23, "par nominal", MUTE)
    for f in FREQS:
        points = torque_curve(V_RATED * f / 50, f, steps=400)
        ax.curve(c, points, color=BLUE if f == F_RATED else INK)
        n_peak, t_peak = max(points, key=lambda p: p[1])
        ax.note(c, max(n_peak, 40), t_peak + 4, f"{f} Hz", anchor="middle")
    return c.render()
