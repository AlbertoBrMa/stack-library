"""Capítulo 10: Bode de la planta del motor (ciclo de trabajo a velocidad) con sus asíntotas."""

import math

from figures.plot_axes import Plot, decades, logspace, ticks
from figures.sig_laplace import draw_bode
from figures.style import BLUE, MUTE
from figures.svg import Canvas

P1, P2 = 72.2596, 1779.0428
K0 = 12 * 45.2938
FREQS = logspace(0.1, 1e4, 400)


def plant(s: complex) -> complex:
    return K0 / ((1 + s / P1) * (1 + s / P2))


def asymptote(f: float) -> float:
    w = 2 * math.pi * f
    return 20 * math.log10(K0) - 20 * math.log10(max(1, w / P1)) - 20 * math.log10(max(1, w / P2))


def draw() -> str:
    c = Canvas(640, 600)
    x_ticks = decades(0.1, 1e4, "Hz")
    x_ticks = [(f, t.replace("1000 Hz", "1 kHz").replace("10000 Hz", "10 kHz")) for f, t in x_ticks]
    mag = Plot(80, 40, 500, 220, (0.1, 1e4), (-40, 60), x_log=True)
    name = "módulo (rad/s por unidad de d)"
    mag.frame(c, x_ticks, ticks(range(-40, 61, 20), unit="dB"), "", name, x_grid=True)
    phase = Plot(80, 330, 500, 200, (0.1, 1e4), (-180, 0), x_log=True)
    phase.frame(c, x_ticks, ticks(range(-180, 1, 45), unit="°"), "frecuencia", "fase", x_grid=True)
    f1, f2 = P1 / (2 * math.pi), P2 / (2 * math.pi)
    mag.curve(c, [(f, asymptote(f)) for f in (0.1, f1, f2, 1e4)], color=MUTE, dashed=True)
    draw_bode(c, mag, phase, plant, FREQS, color=BLUE)
    mag.note(c, f1, 58, "11,5 Hz", color=MUTE, anchor="middle")
    mag.note(c, f2 * 1.2, 31, "283 Hz", color=MUTE)
    phase.curve(c, [(57.07, -180), (57.07, -90)], color=MUTE, dashed=True)
    phase.label(c, 62, -100, "\N{MINUS SIGN}90° en 57 Hz", MUTE)
    return c.render()
