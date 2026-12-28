"""Capítulo 21: la fundamental frente al índice de modulación, con y sin secuencia cero."""

import math

from figures.mach_drives import svpwm_duties
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas


def fundamental_spwm(m: float, steps: int = 720) -> float:
    total = 0.0
    for k in range(steps):
        th = 2 * math.pi * k / steps
        d = [min(1.0, max(0.0, 0.5 + 0.5 * m * math.cos(th - 2 * math.pi * j / 3)))
             for j in range(3)]
        total += (2 * d[0] - d[1] - d[2]) / 3 * math.cos(th)
    return 4 * total / steps


def fundamental_minmax(m: float, steps: int = 720) -> float:
    total = 0.0
    for k in range(steps):
        th = 2 * math.pi * k / steps
        a, b, c = svpwm_duties(m, th)
        total += (2 * a - b - c) / 3 * math.cos(th)
    return 4 * total / steps


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(70, 40, 530, 280, (0, 3), (0, 1.4))
    y_ticks = [*ticks((0, 0.5, 1)), (4 / math.pi, "4/π")]
    ax.frame(c, ticks((0, 0.5, 1, 1.5, 2, 2.5, 3)), y_ticks, "índice de modulación pedido, m",
             "fundamental de v_aN (en Vdc/2)")
    ax.function(c, lambda _m: 4 / math.pi, color=MUTE, dashed=True)
    ms = [3 * k / 150 for k in range(151)]
    ax.curve(c, [(m, fundamental_spwm(m)) for m in ms], color=INK)
    ax.curve(c, [(m, fundamental_minmax(m)) for m in ms], color=BLUE)
    ax.label(c, 1.6, 0.62, "senoidal: lineal hasta 1", INK)
    ax.label(c, 1.6, 0.78, "con secuencia cero: lineal hasta 1,155", BLUE)
    ax.label(c, 2.0, 1.33, "seis pulsos: 4/π = 1,273", MUTE)
    return c.render()
