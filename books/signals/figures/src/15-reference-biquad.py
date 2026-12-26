"""Capítulo 15: Bode del Butterworth de 100 Hz, analógico y digital (bilineal a 10 kHz)."""

import math

from figures.plot_axes import Plot, db, decades, logspace, ticks
from figures.sig_discrete import freq_response
from figures.style import BLUE, MUTE
from figures.svg import Canvas

FS = 10_000
FC = 100.0
FREQS = logspace(10, 4990, 400)


def digital_coefs() -> tuple[list[float], list[float]]:
    k = math.tan(math.pi * FC / FS)
    q = 1 / math.sqrt(2)
    n = 1 / (1 + k / q + k * k)
    b0 = k * k * n
    return [b0, 2 * b0, b0], [1.0, 2 * (k * k - 1) * n, (1 - k / q + k * k) * n]


def analog_db(f: float) -> float:
    w0 = 2 * math.pi * FC
    s = 2j * math.pi * f
    return db(w0**2 / (s * s + math.sqrt(2) * w0 * s + w0**2))


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 280, (10, 5000), (-120, 5), x_log=True)
    y_ticks = ticks(range(-120, 1, 20), unit="dB")
    x_ticks = [*decades(10, 1000, "Hz"), (5000.0, "5 kHz")]
    ax.frame(c, x_ticks, y_ticks, "frecuencia", "|H|", x_grid=True)
    b, a = digital_coefs()
    ax.curve(c, [(f, analog_db(f)) for f in FREQS], color=MUTE, dashed=True)
    ax.curve(c, [(f, db(freq_response(b, a, f, FS))) for f in FREQS], color=BLUE)
    ax.label(c, 14, -14, "\N{MINUS SIGN}3 dB en 100 Hz", BLUE)
    ax.label(c, 1400, -30, "analógico", MUTE)
    ax.label(c, 330, -95, "digital: cero doble en fs/2", BLUE)
    return c.render()
