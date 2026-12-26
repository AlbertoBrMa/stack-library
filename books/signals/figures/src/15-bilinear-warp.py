"""Capítulo 15: compresión de frecuencias de la transformación bilineal a 10 kHz."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

FS = 10_000


def digital(f: float) -> float:
    return FS / math.pi * math.atan(math.pi * f / FS)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 280, (0, 20_000), (0, 6000))
    x_ticks = ticks(range(0, 20_001, 5000), unit="Hz")
    y_ticks = ticks(range(0, 6001, 1000), unit="Hz")
    ax.frame(c, x_ticks, y_ticks, "frecuencia analógica", "frecuencia digital", x_grid=True)
    ax.curve(c, [(0, 0), (6000, 6000)], color=MUTE, dashed=True)
    ax.curve(c, [(0, FS / 2), (20_000, FS / 2)], color=MUTE, dashed=True)
    ax.function(c, digital, color=BLUE)
    for fa in (1000, 3000):
        fd = digital(fa)
        c.circle(*ax.px(fa, fd), 4, fill=BLUE)
    ax.label(c, 1300, 700, "1 kHz → 969 Hz", BLUE)
    ax.label(c, 3400, 2150, "3 kHz → 2406 Hz", BLUE)
    ax.label(c, 11_000, 5350, "fs/2 = 5 kHz", MUTE)
    ax.label(c, 3300, 4300, "sin compresión", MUTE)
    return c.render()
