"""Capítulo 17: respuesta esperada de la cadena (antialias, biquad, retenedor y reconstrucción)."""

import cmath
import math

from figures.plot_axes import Plot, db, logspace, ticks
from figures.sig_discrete import freq_response
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

FS = 10_000
R1, R2, C1, C2 = 7.5e3, 15e3, 22e-9, 10e-9
RF, CF = 1e3, 100e-9
B = [16 / 16384, 31 / 16384, 15 / 16384]
A = [1.0, -31313 / 16384, 14991 / 16384]
POINTS = [20, 50, 100, 200, 500]


def sallen_key(f: float) -> complex:
    s = 2j * math.pi * f
    return 1 / (1 + s * C2 * (R1 + R2) + s * s * R1 * R2 * C1 * C2)


def rc_sk(f: float) -> complex:
    s = 2j * math.pi * f
    vx = 1 + s * C2 * R2
    i_r1 = (vx - 1) / R2 + (vx - 1) * s * C1
    vin = vx + i_r1 * R1
    return 1 / (vin + (vin * s * CF + i_r1) * RF)


def hold(f: float) -> complex:
    x = math.pi * f / FS
    return math.sin(x) / x * cmath.exp(-1j * x)


def chain(f: float) -> complex:
    return sallen_key(f) * freq_response(B, A, f, FS) * hold(f) * rc_sk(f)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 290, (10, 5000), (-80, 5), x_log=True)
    xt = [(10, "10 Hz"), (100, "100 Hz"), (1000, "1 kHz"), (5000, "5 kHz")]
    ax.frame(c, xt, ticks(range(-80, 1, 20), unit="dB"), "frecuencia", "ganancia", x_grid=True)
    fs = logspace(10, 4900, 400)
    ax.function(c, lambda f: db(sallen_key(f)), fs, color=YEL, dashed=True)
    ax.function(c, lambda f: db(freq_response(B, A, f, FS)), fs, color=BLUE, dashed=True)
    ax.function(c, lambda f: db(chain(f)), fs, color=INK)
    for f in POINTS:
        c.circle(*ax.px(f, db(chain(f))), 4, fill=INK)
    ax.label(c, 1300, -8, "Sallen-Key A", YEL)
    ax.label(c, 210, -40, "biquad solo", BLUE)
    ax.label(c, 600, -62, "la cadena entera", INK)
    ax.note(c, 112, 1.8, "\N{MINUS SIGN}3 dB en 100 Hz", color=MUTE)
    return c.render()
