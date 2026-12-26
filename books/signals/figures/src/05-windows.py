"""Capítulo 5: respuesta en frecuencia de cuatro ventanas."""

import cmath
import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

N = 64
FLOOR = -120.0
FLAT_TOP = [0.21557895, 0.41663158, 0.277263158, 0.083578947, 0.006947368]
WINDOWS = [
    ([1.0], MUTE, "rectangular", (6.2, -6.0)),
    ([0.5, 0.5], BLUE, "Hann", (6.2, -15.0)),
    ([0.42, 0.5, 0.08], YEL, "Blackman", (9.2, -6.0)),
    (FLAT_TOP, INK, "flat-top", (9.2, -15.0)),
]


def response_db(coefs: list[float]) -> list[tuple[float, float]]:
    w = [sum((-1) ** k * a * math.cos(2 * math.pi * k * i / N) for k, a in enumerate(coefs))
         for i in range(N)]
    peak = sum(w)
    points = []
    for step in range(0, 241):
        b = step * 0.05
        value = abs(sum(v * cmath.exp(-2j * math.pi * b * i / N) for i, v in enumerate(w))) / peak
        points.append((b, max(20 * math.log10(max(value, 1e-12)), FLOOR)))
    return points


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0, 12), (FLOOR, 5))
    y_ticks = ticks([-120, -100, -80, -60, -40, -20, 0], unit="dB")
    ax.frame(c, ticks(range(0, 13, 2)), y_ticks, "distancia al centro (bins)", "respuesta")
    for coefs, color, name, (lx, ly) in WINDOWS:
        ax.curve(c, response_db(coefs), color=color)
        ax.label(c, lx, ly, name, color)
    return c.render()
