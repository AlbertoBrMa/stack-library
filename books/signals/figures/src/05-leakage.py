"""Capítulo 5: fugas de un tono a medio bin, sin ventana y con la de Hann."""

import cmath
import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

N = 64
FLOOR = -100.0


def spectrum_db(offset: float, window: list[float]) -> list[tuple[float, float]]:
    """Amplitud normalizada (dB) de los 21 bins alrededor de un tono a `offset` bins del central."""
    center = N // 4
    samples = [math.cos(2 * math.pi * (center + offset) * i / N) * window[i] for i in range(N)]
    gain = sum(window) / 2
    points = []
    for k in range(-10, 11):
        value = abs(sum(s * cmath.exp(-2j * math.pi * (center + k) * i / N)
                        for i, s in enumerate(samples))) / gain
        points.append((k - offset, max(20 * math.log10(max(value, 1e-12)), FLOOR)))
    return points


def connect(ax: Plot, c: Canvas, points: list[tuple[float, float]], color: str) -> None:
    ax.curve(c, points, color=color, width=1.0)
    for x, y in points:
        c.circle(*ax.px(x, y), 3, fill=color)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (-10.5, 10.5), (FLOOR, 5))
    y_ticks = ticks([-100, -80, -60, -40, -20, 0], unit="dB")
    ax.frame(c, ticks(range(-10, 11, 2)), y_ticks, "distancia al tono (bins)", "amplitud")
    rect = [1.0] * N
    hann = [0.5 - 0.5 * math.cos(2 * math.pi * i / N) for i in range(N)]
    on_bin = spectrum_db(0.0, rect)
    c.circle(*ax.px(0, on_bin[10][1]), 4, fill=MUTE)
    connect(ax, c, spectrum_db(0.5, rect), BLUE)
    connect(ax, c, spectrum_db(0.5, hann), YEL)
    ax.label(c, 1.8, -8, "tono en un bin (gris)", MUTE)
    ax.label(c, -10.3, -12, "a medio bin, rectangular", BLUE)
    ax.label(c, -10.3, -86, "a medio bin, Hann", YEL)
    return c.render()
