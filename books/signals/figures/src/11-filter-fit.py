"""Capítulo 11: los puntos medidos del filtro y el segundo orden ajustado por mínimos cuadrados."""

import math

from figures.plot_axes import Plot, decades, logspace, ticks
from figures.sig_laplace import draw_bode
from figures.style import BG, BLUE, MUTE, YEL
from figures.svg import Canvas

F0, Q = 1012.0, 0.705
FREQS = logspace(50, 2e4, 400)
MEASURED = [
    (100, 1.00, -8.1),
    (300, 0.99, -25.0),
    (600, 0.94, -52.7),
    (1000, 0.71, -89.2),
    (1500, 0.41, -119.6),
    (3000, 0.113, -151.7),
]
OUTSIDE = (10000, 0.0102, -172.6)


def fitted(s: complex) -> complex:
    w0 = 2 * math.pi * F0
    return 1 / (1 + s / (Q * w0) + (s / w0) ** 2)


def dot(c: Canvas, plot: Plot, x: float, y: float, color: str) -> None:
    px, py = plot.px(x, y)
    c.circle(px, py, 5, fill=BG, stroke=color)


def draw() -> str:
    c = Canvas(640, 600)
    x_ticks = [(f, t.replace("000 Hz", " kHz")) for f, t in decades(100, 1e4, "Hz")]
    mag = Plot(80, 40, 500, 220, (50, 2e4), (-50, 10), x_log=True)
    mag.frame(c, x_ticks, ticks(range(-50, 11, 10), unit="dB"), "", "módulo", x_grid=True)
    phase = Plot(80, 330, 500, 200, (50, 2e4), (-180, 0), x_log=True)
    phase.frame(c, x_ticks, ticks(range(-180, 1, 45), unit="°"), "frecuencia", "fase", x_grid=True)
    draw_bode(c, mag, phase, fitted, FREQS, color=BLUE)
    for f, g, deg in MEASURED:
        dot(c, mag, f, 20 * math.log10(g), YEL)
        dot(c, phase, f, deg, YEL)
    f, g, deg = OUTSIDE
    dot(c, mag, f, 20 * math.log10(g), MUTE)
    dot(c, phase, f, deg, MUTE)
    mag.label(c, 60, -30, "ajuste: 1012 Hz, Q = 0,705", BLUE)
    mag.label(c, 60, -38, "\N{BULLET} medidas usadas en el ajuste", YEL)
    mag.label(c, 1500, -46, "10 kHz, fuera de la banda", MUTE)
    return c.render()
