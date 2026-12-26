"""Capítulo 11: el Bode del motor medido con la detección síncrona y el modelo identificado."""

import math

from figures.plot_axes import Plot, decades, logspace, ticks
from figures.style import BG, BLUE, MUTE, YEL
from figures.svg import Canvas

K, TAU, THETA = 43.08, 13.8e-3, 0.58e-3
FREQS = logspace(0.2, 200, 300)
MEASURED = [
    (0.488, 43.08, -2.5),
    (0.977, 42.97, -5.1),
    (1.953, 42.51, -10.0),
    (3.906, 40.83, -19.6),
    (7.812, 35.70, -35.8),
    (15.625, 25.55, -56.8),
    (31.25, 14.81, -76.1),
    (62.5, 7.52, -92.0),
]


def model_db(f: float) -> float:
    w = 2 * math.pi * f
    return 20 * math.log10(K / math.hypot(1, w * TAU))


def model_deg(f: float) -> float:
    w = 2 * math.pi * f
    return -math.degrees(math.atan(w * TAU) + w * THETA)


def dot(c: Canvas, plot: Plot, x: float, y: float) -> None:
    px, py = plot.px(x, y)
    c.circle(px, py, 5, fill=BG, stroke=YEL)


def draw() -> str:
    c = Canvas(640, 600)
    x_ticks = decades(1, 100, "Hz")
    mag = Plot(80, 40, 500, 220, (0.2, 200), (10, 40), x_log=True)
    name = "módulo (cuentas/ms por unidad de d)"
    mag.frame(c, x_ticks, ticks(range(10, 41, 10), unit="dB"), "", name, x_grid=True)
    phase = Plot(80, 330, 500, 200, (0.2, 200), (-135, 0), x_log=True)
    phase.frame(c, x_ticks, ticks(range(-135, 1, 45), unit="°"), "frecuencia", "fase", x_grid=True)
    mag.curve(c, [(f, model_db(f)) for f in FREQS], color=BLUE)
    phase.curve(c, [(f, model_deg(f)) for f in FREQS], color=BLUE)
    no_delay = [(f, -math.degrees(math.atan(2 * math.pi * f * TAU))) for f in FREQS]
    phase.curve(c, no_delay, color=MUTE, dashed=True)
    for f, g, deg in MEASURED:
        dot(c, mag, f, 20 * math.log10(g))
        dot(c, phase, f, deg)
    fc = 1 / (2 * math.pi * TAU)
    mag.curve(c, [(fc, 10), (fc, 40)], color=MUTE, dashed=True)
    mag.label(c, fc * 1.1, 37, "11,5 Hz", MUTE)
    model = "modelo: K = 43,1; \N{GREEK SMALL LETTER TAU} = 13,8 ms; retardo 0,58 ms"
    mag.label(c, 0.25, 16, model, BLUE)
    mag.label(c, 0.25, 12, "\N{BULLET} medidas (simulación del firmware)", YEL)
    phase.label(c, 20, -40, "sin el retardo", MUTE)
    return c.render()
