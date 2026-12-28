"""Capítulo 10: impedancia del devanado de 230 V en vacío frente a la frecuencia (modelo lineal)."""

import math

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, MUTE
from figures.svg import Canvas

R1, LD1, LM, RFE = 612.0, 36.6e-3, 36.5634, 130e3


def z_open(f: float) -> float:
    w = 2 * math.pi * f
    branch = 1 / (1 / RFE + 1 / (1j * w * LM))
    return abs(complex(R1, w * LD1) + branch)


def draw() -> str:
    c = Canvas(640, 370)
    ax = Plot(90, 40, 500, 260, (5, 500), (300, 1e5), x_log=True, y_log=True)
    x_ticks = [(5.0, "5 Hz"), (10.0, "10 Hz"), (20.0, "20"), (50.0, "50"), (100.0, "100"),
               (200.0, "200"), (500.0, "500 Hz")]
    y_ticks = [(1e3, "1 kΩ"), (1e4, "10 kΩ"), (1e5, "100 kΩ")]
    ax.frame(c, x_ticks, y_ticks, "frecuencia", "|Z| del devanado de 230 V", x_grid=True)
    fs = logspace(5, 500, 200)
    ax.function(c, lambda f: R1, fs, color=MUTE, dashed=True)
    ax.function(c, lambda f: 2 * math.pi * f * LM, logspace(5, 500, 50), color=MUTE, dashed=True)
    ax.function(c, z_open, fs, color=BLUE)
    for f in (10.0, 50.0, 200.0):
        c.circle(*ax.px(f, z_open(f)), 4, fill=BLUE)
    ax.label(c, 6, 450, "R1 = 612 Ω", MUTE)
    ax.label(c, 60, 4500, "ωLm, 36,6 H", MUTE)
    ax.label(c, 5.5, 30000, "|Z|: 11,5 kΩ a 50 Hz", BLUE)
    return c.render()
