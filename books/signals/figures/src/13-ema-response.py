"""Capítulo 13: la media exponencial (alfa = 1/16, 10 kHz) frente al RC de la misma tau."""

import math

from figures.plot_axes import Plot, db, logspace
from figures.sig_discrete import freq_response
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

FS = 10_000.0
ALPHA = 1 / 16
TAU = -1 / FS / math.log(1 - ALPHA)
FREQS = logspace(10, 5000, 300)
X_TICKS = [(10.0, "10 Hz"), (100.0, "100 Hz"), (1000.0, "1 kHz"), (5000.0, "5 kHz")]
Y_TICKS = [(0.0, "0 dB"), (-10.0, "\N{MINUS SIGN}10"), (-20.0, "\N{MINUS SIGN}20"),
           (-30.0, "\N{MINUS SIGN}30"), (-40.0, "\N{MINUS SIGN}40")]


def rc(f: float) -> float:
    return db(1 / complex(1, 2 * math.pi * f * TAU))


def ema(f: float) -> float:
    return db(freq_response([ALPHA], [1, ALPHA - 1], f, FS))


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 520, 250, (10, 5000), (-40, 3), x_log=True)
    ax.frame(c, X_TICKS, Y_TICKS, "frecuencia", "ganancia", x_grid=True)
    c.line([ax.px(5000, -40), ax.px(5000, 3)], color=MUTE, dashed=True)
    ax.note(c, 4800, -37, "fs/2", color=MUTE, anchor="end")
    ax.function(c, rc, FREQS, color=INK, dashed=True)
    ax.function(c, ema, FREQS, color=BLUE)
    ax.label(c, 12, -6, "corte: 102,7 Hz", MUTE)
    ax.label(c, 1300, -24, "media exponencial", BLUE)
    ax.label(c, 700, -33, "RC de 1,55 ms", INK)
    return c.render()
