"""Capítulo 7: el factor exponencial convierte el escalón en una curva de área finita."""

import math
from collections.abc import Callable

from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

SIGMA = "\N{GREEK SMALL LETTER SIGMA}"


def decay(sigma: float) -> Callable[[float], float]:
    return lambda t: math.exp(-sigma * t)


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(70, 40, 520, 240, (0, 5), (0, 1.1))
    ax.frame(c, ticks(range(6), unit="s"), ticks([0, 0.25, 0.5, 0.75, 1], 2), "tiempo", "valor")
    ax.curve(c, [(0, 1), (5, 1)], color=MUTE, dashed=True)
    ax.label(c, 2.6, 1.0, "escalón f(t) = 1: área infinita", MUTE)
    curves = ((0.5, INK, (2.0, 0.45)), (1.0, BLUE, (1.25, 0.31)), (2.0, YEL, (0.6, 0.06)))
    for sigma, color, at in curves:
        ax.function(c, decay(sigma), color=color)
        text = f"{SIGMA} = {decimal(sigma)}: área 1/{SIGMA} = {decimal(1 / sigma)}"
        ax.label(c, at[0], at[1], text, color)
    return c.render()
