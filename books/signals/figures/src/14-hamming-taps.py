"""Capítulo 14: los 31 coeficientes del FIR de Hamming (paso bajo de 1 kHz a 10 kHz)."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_discrete import signed_stems
from figures.style import BLUE, MUTE
from figures.svg import Canvas

N = 31


def taps() -> list[float]:
    wc = 2 * math.pi * 1000 / 10_000
    out = []
    for n in range(N):
        m = n - (N - 1) / 2
        ideal = wc / math.pi if m == 0 else math.sin(wc * m) / (math.pi * m)
        out.append(ideal * (0.54 - 0.46 * math.cos(2 * math.pi * n / (N - 1))))
    total = sum(out)
    return [t / total for t in out]


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(80, 40, 520, 220, (-1, 31), (-0.07, 0.22))
    y_ticks = ticks([-0.05, 0, 0.05, 0.1, 0.15, 0.2], 2)
    ax.frame(c, ticks(range(0, 31, 5)), y_ticks, "k (número del coeficiente)", "h[k]")
    ax.curve(c, [(-1, 0), (31, 0)], color=MUTE)
    signed_stems(ax, c, list(enumerate(taps())), color=BLUE)
    ax.label(c, 17, 0.205, "h[15] = 0,2: el centro", BLUE)
    ax.label(c, 0.5, -0.058, "ceros en 0, 5, 10, 20, 25 y 30", MUTE)
    return c.render()
