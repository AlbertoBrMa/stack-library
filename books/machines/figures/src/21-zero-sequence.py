"""Capítulo 21: la referencia senoidal y la de secuencia cero min-max, con m = 1,15."""

import math

from figures.mach_drives import svpwm_duties
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

M = 1.15


def draw() -> str:
    c = Canvas(640, 470)
    x_ticks = ticks(range(0, 361, 60), unit="°")
    ax = Plot(70, 40, 530, 210, (0, 360), (-0.15, 1.3))
    ax.frame(c, x_ticks, ticks((0, 0.5, 1)), "", "ciclo de trabajo de la fase a")
    ax.function(c, lambda _x: 0.0, color=MUTE)
    ax.function(c, lambda _x: 1.0, color=MUTE)
    ax.function(c, lambda x: 0.5 + 0.5 * M * math.cos(math.radians(x)), color=MUTE, dashed=True)
    ax.function(c, lambda x: svpwm_duties(M, math.radians(x))[0], color=BLUE)
    ax.label(c, 60, 1.2, "senoidal pura: se sale", MUTE)
    ax.label(c, 185, 0.34, "con secuencia cero: cabe", BLUE)
    zero = Plot(70, 320, 530, 90, (0, 360), (-0.18, 0.18))
    zero.frame(c, x_ticks, ticks((-0.15, 0, 0.15)), "ángulo eléctrico", "secuencia cero sumada")

    def injected(x: float) -> float:
        th = math.radians(x)
        refs = [M * math.cos(th - 2 * math.pi * k / 3) for k in range(3)]
        return -0.25 * (max(refs) + min(refs))

    zero.function(c, injected, color=YEL)
    return c.render()
