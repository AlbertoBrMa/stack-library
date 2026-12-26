"""Capítulo 13: impedancia de un electrolítico sano, seco y de un cerámico de 1 microfaradio."""

import math

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas


def z_cap(c: float, esr: float, esl: float, f: float) -> float:
    w = 2 * math.pi * f
    return abs(complex(esr, w * esl - 1 / (w * c)))


def draw() -> str:
    canvas = Canvas(620, 360)
    p = Plot(70, 40, 520, 250, (100, 1e7), (1e-3, 1e4), x_log=True, y_log=True)
    x_ticks = [(100, "100 Hz"), (1e3, "1 kHz"), (1e4, "10 kHz"), (1e5, "100 kHz"),
               (1e6, "1 MHz"), (1e7, "10 MHz")]
    y_ticks = [(1e-3, "1 mΩ"), (1e-2, "10 mΩ"), (0.1, "100 mΩ"), (1, "1 Ω"), (10, "10 Ω"),
               (100, "100 Ω"), (1e3, "1 kΩ"), (1e4, "10 kΩ")]
    p.frame(canvas, x_ticks, y_ticks, "frecuencia", "|Z|", x_grid=True)
    fs = logspace(100, 1e7, 300)
    curves = [
        (100e-6, 0.13, 5e-9, BLUE, "100 \N{MICRO SIGN}F sano: 0,13 Ω", 1.5e3, 0.04),
        (100e-6, 3.0, 5e-9, YEL, "100 \N{MICRO SIGN}F seco: 3 Ω", 9e5, 7),
        (1e-6, 0.01, 1e-9, INK, "1 \N{MICRO SIGN}F cerámico", 3e3, 250),
    ]
    for c, esr, esl, color, text, lx, ly in curves:
        p.curve(canvas, [(f, z_cap(c, esr, esl, f)) for f in fs], color=color)
        p.label(canvas, lx, ly, text, color)
    x = p.x(1e5)
    canvas.line([(x, p.top), (x, p.bottom)], color=MUTE, dashed=True)
    p.note(canvas, 1.15e5, 0.0022, "100 kHz: el medidor de ESR", color=MUTE)
    return canvas.render()
