"""Capítulo 8: un cero en el semiplano izquierdo y uno en el derecho, ante un escalón."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas


def step(zero_sign: float, t: float) -> float:
    """Escalón de 5·(1 + zero_sign·s/2)/((s + 1)(s + 5)); zero_sign = 0 es sin cero."""
    # Residuos en s = -1 y s = -5 del escalón (el del origen vale 1).
    r1 = 5 * (1 - zero_sign / 2) / (-1 * 4)
    r5 = 5 * (1 - zero_sign * 5 / 2) / (-5 * -4)
    return 1 + r1 * math.exp(-t) + r5 * math.exp(-5 * t)


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(70, 40, 520, 240, (0, 5), (-0.4, 1.2))
    y_ticks = ticks([-0.4, 0, 0.4, 0.8, 1.2], 1)
    ax.frame(c, ticks(range(6), unit="s"), y_ticks, "tiempo", "salida")
    ax.curve(c, [(0, 0), (5, 0)], color=MUTE)
    ax.function(c, lambda t: step(1, t), color=BLUE)
    ax.function(c, lambda t: step(0, t), color=MUTE, dashed=True)
    ax.function(c, lambda t: step(-1, t), color=YEL)
    ax.label(c, 0.45, 0.62, "cero en \N{MINUS SIGN}2", BLUE)
    ax.label(c, 1.55, 0.55, "sin cero", MUTE)
    ax.label(c, 0.55, -0.27, "cero en +2: empieza al revés", YEL)
    return c.render()
