"""Capítulo 14: FIR paso bajo de 31 coeficientes (1 kHz a 10 kHz) con tres ventanas."""

import math
from collections.abc import Callable

from figures.plot_axes import Plot, db, ticks
from figures.sig_discrete import freq_response
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

FS = 10_000
N = 31
FREQS = [5 * k for k in range(1001)]

type Window = Callable[[int], float]

WINDOWS: dict[str, Window] = {
    "rectangular": lambda n: 1.0,
    "hamming": lambda n: 0.54 - 0.46 * math.cos(2 * math.pi * n / (N - 1)),
    "blackman": lambda n: (
        0.42 - 0.5 * math.cos(2 * math.pi * n / (N - 1))
        + 0.08 * math.cos(4 * math.pi * n / (N - 1))
    ),
}


def lowpass(window: Window, fc: float = 1000) -> list[float]:
    wc = 2 * math.pi * fc / FS
    taps = []
    for n in range(N):
        m = n - (N - 1) / 2
        ideal = wc / math.pi if m == 0 else math.sin(wc * m) / (math.pi * m)
        taps.append(ideal * window(n))
    total = sum(taps)
    return [t / total for t in taps]


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 280, (0, 5000), (-100, 5))
    y_ticks = ticks(range(-100, 1, 20), unit="dB")
    ax.frame(c, ticks(range(0, 5001, 1000), unit="Hz"), y_ticks, "frecuencia", "|H|",
             x_grid=True)
    for name, color in (("rectangular", INK), ("hamming", BLUE), ("blackman", YEL)):
        h = lowpass(WINDOWS[name])
        points = [(f, db(freq_response(h, [1], f, FS))) for f in FREQS]
        ax.curve(c, points, color=color)
    ax.label(c, 3300, -30, "rectangular: \N{MINUS SIGN}23 dB", INK)
    ax.label(c, 3300, -50, "Hamming: \N{MINUS SIGN}51 dB", BLUE)
    ax.label(c, 2600, -94, "Blackman: \N{MINUS SIGN}76 dB", YEL)
    return c.render()
