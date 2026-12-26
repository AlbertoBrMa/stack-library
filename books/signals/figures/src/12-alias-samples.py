"""Capítulo 12: una senoide de 9 kHz muestreada a 10 kHz deja las muestras de una de 1 kHz."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_discrete import signed_stems
from figures.style import BLUE, MUTE
from figures.svg import Canvas

FS = 10_000.0


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(70, 40, 540, 220, (0, 1.0), (-1.2, 1.2))
    ax.frame(
        c, ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], 1, "ms"), ticks([-1, 0, 1]),
        "tiempo", "amplitud",
    )
    ax.function(c, lambda t: math.cos(2 * math.pi * 9 * t), steps=900, color=MUTE)
    ax.function(c, lambda t: math.cos(2 * math.pi * t), color=BLUE, dashed=True)
    samples = [(n / 10, math.cos(2 * math.pi * 9000 * n / FS)) for n in range(11)]
    signed_stems(ax, c, samples, color=BLUE)
    ax.label(c, 0.03, -1.12, "9 kHz", MUTE)
    ax.label(c, 0.12, 1.17, "1 kHz: lo que dicen las muestras", BLUE)
    return c.render()
