"""Capítulo 10: la antirresonancia de dos condensadores de valores distintos en paralelo."""

import math
from collections.abc import Sequence

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

MOUNT = 1e-9
FS = logspace(1e5, 1e9, 500)
SMALL = (100e-9, 0.030, 0.8e-9)
MEDIUM = (1e-6, 0.010, 0.8e-9)
LARGE = (10e-6, 0.005, 1e-9)
TARGET = 0.83
DECADES = [(1e5, "100 kHz"), (1e6, "1 MHz"), (1e7, "10 MHz"), (1e8, "100 MHz"), (1e9, "1 GHz")]
OHMS = [
    (1e-3, "1 m\N{OHM SIGN}"),
    (1e-2, "10 m\N{OHM SIGN}"),
    (1e-1, "0,1 \N{OHM SIGN}"),
    (1.0, "1 \N{OHM SIGN}"),
    (10.0, "10 \N{OHM SIGN}"),
    (100.0, "100 \N{OHM SIGN}"),
]


def network(f: float, caps: Sequence[tuple[float, float, float]]) -> float:
    """|Z| de varios condensadores en paralelo, cada uno con su ESR, su ESL y 1 nH de montaje."""
    w = 2 * math.pi * f
    admittance = sum(1 / complex(esr, w * (esl + MOUNT) - 1 / (w * c)) for c, esr, esl in caps)
    return abs(1 / admittance)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 290, (1e5, 1e9), (1e-3, 1e2), x_log=True, y_log=True)
    ax.frame(c, DECADES, OHMS, "frecuencia", "|Z| de la red vista desde el chip", x_grid=True)
    y = ax.px(1e5, TARGET)[1]
    c.line([(ax.left, y), (ax.left + ax.width, y)], color=MUTE, width=THIN * 2, dashed=True)
    ax.label(c, 1.1e5, TARGET * 1.6, "objetivo del ATmega: 0,83 \N{OHM SIGN}", MUTE)
    ax.function(c, lambda f: network(f, [SMALL]), FS, color=BLUE)
    ax.function(c, lambda f: network(f, [LARGE, SMALL]), FS, color=YEL)
    ax.function(c, lambda f: network(f, [LARGE, MEDIUM, SMALL]), FS, color=INK, dashed=True)
    ax.label(c, 1.1e5, 30, "100 nF solo", BLUE)
    ax.label(c, 1.1e7, 0.5, "10 \N{MICRO SIGN}F + 100 nF: pico de 0,31 \N{OHM SIGN}", YEL)
    ax.label(c, 1.1e5, 0.004, "10 \N{MICRO SIGN}F + 1 \N{MICRO SIGN}F + 100 nF", INK)
    return c.render()
