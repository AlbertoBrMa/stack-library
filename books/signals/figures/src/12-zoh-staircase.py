"""Capítulo 12: el retenedor de orden cero dibuja una escalera retrasada medio periodo."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_discrete import hold
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

TS = 0.1  # ms


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(70, 40, 540, 220, (0, 1.0), (-1.2, 1.2))
    ax.frame(
        c, ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], 1, "ms"), ticks([-1, 0, 1]),
        "tiempo", "amplitud",
    )
    ax.function(c, lambda t: math.sin(2 * math.pi * t), color=MUTE)
    ax.function(c, lambda t: math.sin(2 * math.pi * (t - TS / 2)), color=INK, dashed=True)
    samples = [(n * TS, math.sin(2 * math.pi * n * TS)) for n in range(10)]
    hold(ax, c, samples, TS, color=BLUE)
    for x, y in samples:
        c.circle(*ax.px(x, y), 2.5, fill=BLUE)
    ax.label(c, 0.02, 1.1, "1 kHz original", MUTE)
    ax.label(c, 0.56, 0.9, "retrasada Ts/2 = 50 \N{MICRO SIGN}s", INK)
    ax.label(c, 0.62, -1.12, "escalera del ZOH", BLUE)
    return c.render()
