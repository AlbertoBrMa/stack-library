"""Capítulo 10: impedancia de los tres condensadores de desacoplo de referencia."""

import math

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

FS = logspace(1e4, 1e9, 400)
DECADES = [
    (1e4, "10 kHz"),
    (1e5, "100 kHz"),
    (1e6, "1 MHz"),
    (1e7, "10 MHz"),
    (1e8, "100 MHz"),
    (1e9, "1 GHz"),
]
OHMS = [
    (1e-3, "1 m\N{OHM SIGN}"),
    (1e-2, "10 m\N{OHM SIGN}"),
    (1e-1, "0,1 \N{OHM SIGN}"),
    (1.0, "1 \N{OHM SIGN}"),
    (10.0, "10 \N{OHM SIGN}"),
    (100.0, "100 \N{OHM SIGN}"),
    (1000.0, "1 k\N{OHM SIGN}"),
]


def z(f: float, c: float, esr: float, esl: float) -> float:
    w = 2 * math.pi * f
    return abs(complex(esr, w * esl - 1 / (w * c)))


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 290, (1e4, 1e9), (1e-3, 1e3), x_log=True, y_log=True)
    ax.frame(c, DECADES, OHMS, "frecuencia", "|Z| del condensador", x_grid=True)
    ax.function(c, lambda f: 1 / (2 * math.pi * f * 100e-9), FS, color=MUTE, dashed=True)
    ax.function(c, lambda f: z(f, 10e-6, 0.005, 1e-9), FS, color=INK)
    ax.function(c, lambda f: z(f, 1e-6, 0.010, 0.8e-9), FS, color=YEL)
    ax.function(c, lambda f: z(f, 100e-9, 0.030, 0.8e-9), FS, color=BLUE)
    ax.label(c, 1.2e4, 0.6, "10 \N{MICRO SIGN}F", INK)
    ax.label(c, 1.2e4, 6, "1 \N{MICRO SIGN}F", YEL)
    ax.label(c, 1.2e4, 60, "100 nF", BLUE)
    ax.label(c, 2.5e7, 2.2e-3, "100 nF ideal", MUTE)
    ax.label(c, 1.1e7, 4, "ESL: las tres suben juntas", INK)
    return c.render()
