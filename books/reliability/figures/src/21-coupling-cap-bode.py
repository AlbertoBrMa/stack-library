"""Capítulo 21: el corte de graves del amplificador de auriculares con el condensador seco."""

import math

from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

R_TOTAL = 59.0   # ohmios: 32 de los auriculares y unos 27 de salida (simulación del capítulo)
F_LO, F_HI = 10.0, 20e3


def drop(f: float, c: float) -> float:
    fc = 1 / (2 * math.pi * R_TOTAL * c)
    return -10 * math.log10(1 + (fc / f) ** 2)


def draw() -> str:
    canvas = Canvas(660, 330)
    ax = Plot(70, 40, 560, 220, (F_LO, F_HI), (-21, 1), x_log=True)
    xs = [(10.0, "10 Hz"), (100.0, "100 Hz"), (1e3, "1 kHz"), (10e3, "10 kHz")]
    ax.frame(canvas, xs, ticks([-21, -18, -15, -12, -9, -6, -3, 0], unit="dB"), "frecuencia",
             "ganancia relativa a la de 1 kHz", x_grid=True)
    fs = logspace(F_LO, F_HI, 300)
    ax.curve(canvas, [(50, -21), (50, 1)], color=MUTE, dashed=True)
    ax.curve(canvas, [(F_LO, -3), (F_HI, -3)], color=MUTE, dashed=True)
    for c, color in ((470e-6, BLUE), (47e-6, YEL), (22e-6, MUTE)):
        ax.curve(canvas, [(f, drop(f, c)) for f in fs], color=color)
    ax.label(canvas, 1200, -1.6, "470 \N{MICRO SIGN}F: sano", BLUE)
    ax.label(canvas, 75, -9, "47 \N{MICRO SIGN}F", YEL)
    ax.label(canvas, 160, -12.5, "22 \N{MICRO SIGN}F", MUTE)
    ax.note(canvas, 53, -19.5, "50 Hz", color=MUTE)
    return canvas.render()
