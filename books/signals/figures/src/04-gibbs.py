"""Capítulo 4: sumas parciales de la cuadrada de ±1 y el pico de Gibbs."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas


def partial(t: float, harmonics: int) -> float:
    odd = range(1, harmonics + 1, 2)
    return sum(4 / (math.pi * n) * math.sin(2 * math.pi * n * t) for n in odd)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 280, (0, 1), (-1.4, 1.4))
    ax.frame(c, ticks([0, 0.25, 0.5, 0.75, 1], 2, "ms"), ticks([-1, -0.5, 0, 0.5, 1], 1),
             "tiempo (cuadrada de 1 kHz)", "")
    ax.curve(c, [(0, 1), (0.5, 1), (0.5, -1), (1, -1)], color=INK, dashed=True)
    xs = [k / 2000 for k in range(2001)]
    ax.function(c, lambda t: partial(t, 1), xs, color=MUTE)
    ax.function(c, lambda t: partial(t, 7), xs, color=YEL)
    ax.function(c, lambda t: partial(t, 39), xs, color=BLUE)
    ax.label(c, 0.56, 1.2, "solo la fundamental (pico 1,27)", MUTE)
    ax.label(c, 0.56, 0.55, "hasta el armónico 7", YEL)
    ax.label(c, 0.56, 0.3, "hasta el armónico 39", BLUE)
    ax.label(c, 0.03, 1.33, "pico de Gibbs: 1,18", BLUE)
    return c.render()
