"""Capítulo 7: la respuesta de la escalera RC a un escalón, suma de una exponencial por polo."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

P1, P2 = -381.966, -2618.034
R1, R2 = -1.1708, 0.1708


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 520, 260, (0, 10), (-1.2, 1.2))
    y_ticks = ticks([-1.2, -0.8, -0.4, 0, 0.4, 0.8, 1.2], 1, "V")
    ax.frame(c, ticks(range(0, 11, 2), unit="ms"), y_ticks, "tiempo", "tensión")
    ax.curve(c, [(0, 1), (10, 1)], color=MUTE, dashed=True)
    ax.function(c, lambda t: R1 * math.exp(P1 * t / 1000), color=BLUE)
    ax.function(c, lambda t: R2 * math.exp(P2 * t / 1000), color=YEL)
    ax.function(
        c, lambda t: 1 + R1 * math.exp(P1 * t / 1000) + R2 * math.exp(P2 * t / 1000), color=INK
    )
    ax.label(c, 6.3, 1.12, "1 (polo en 0, el escalón)", MUTE)
    ax.label(c, 4.0, 0.74, "v2(t): la suma", INK)
    ax.label(c, 2.6, -0.62, "\N{MINUS SIGN}1,1708·e^(\N{MINUS SIGN}382t): polo lento", BLUE)
    ax.label(c, 1.2, 0.3, "0,1708·e^(\N{MINUS SIGN}2618t): polo rápido", YEL)
    return c.render()
