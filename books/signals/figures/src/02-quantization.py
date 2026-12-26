"""Capítulo 2: una senoide cuantificada con 3 bits y el error de cuantificación, entre ±q/2."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

LEVELS = 8


def signal(t: float) -> float:
    return 4 + 3.9 * math.sin(2 * math.pi * t)


def quantized(t: float) -> float:
    return min(LEVELS - 1, math.floor(signal(t))) + 0.5


def draw() -> str:
    c = Canvas(640, 520)
    xs = [k / 800 for k in range(801)]
    top = Plot(80, 40, 500, 240, (0, 1), (0, 8))
    top.frame(c, ticks([0, 0.25, 0.5, 0.75, 1]), ticks(range(9)), "",
              "tensión en escalones q (3 bits: 8 códigos)")
    top.curve(c, [(t, signal(t)) for t in xs], color=MUTE, dashed=True)
    top.curve(c, [(t, quantized(t)) for t in xs], color=BLUE)
    top.label(c, 0.53, 7.2, "salida del cuantificador", BLUE)
    top.label(c, 0.68, 3.4, "entrada", MUTE)
    bottom = Plot(80, 340, 500, 120, (0, 1), (-0.6, 0.6))
    bottom.frame(c, ticks([0, 0.25, 0.5, 0.75, 1]),
                 [(-0.5, "\N{MINUS SIGN}q/2"), (0, "0"), (0.5, "+q/2")],
                 "tiempo (un periodo)", "error = salida \N{MINUS SIGN} entrada")
    bottom.curve(c, [(t, quantized(t) - signal(t)) for t in xs], color=INK)
    return c.render()
