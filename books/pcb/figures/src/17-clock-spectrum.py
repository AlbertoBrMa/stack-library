"""Capítulo 17: armónicos de una señal de reloj de 8 MHz con flancos de 3 ns y su envolvente."""

import math

from figures.plot_axes import Plot, decades, ticks
from figures.style import BLUE, MUTE, SMALL_SIZE, YEL, YEL_BG, text_width
from figures.svg import Canvas, TextStyle

AMPLITUDE = 5.0
FREQ = 8e6
DUTY = 0.5
RISE = 3e-9
F_MIN, F_MAX = 1.0, 1000.0  # MHz
DB_MIN, DB_MAX = 40.0, 140.0
RADIATED_FROM = 30.0  # MHz


def dbuv(volts: float) -> float:
    return 20 * math.log10(volts / 1e-6)


def sinc(x: float) -> float:
    return math.sin(x) / x


def harmonic(n: int) -> float:
    shape = abs(sinc(n * math.pi * DUTY)) * abs(sinc(n * math.pi * RISE * FREQ))
    amp = 2 * AMPLITUDE * DUTY * shape
    return dbuv(amp)


def envelope(f_hz: float) -> float:
    t_on = DUTY / FREQ
    shape = min(1, 1 / (math.pi * f_hz * t_on)) * min(1, 1 / (math.pi * f_hz * RISE))
    amp = 2 * AMPLITUDE * DUTY * shape
    return dbuv(amp)


def draw() -> str:
    c = Canvas(640, 380)
    plot = Plot(70, 40, 540, 270, (F_MIN, F_MAX), (DB_MIN, DB_MAX), x_log=True)
    x30 = plot.x(RADIATED_FROM)
    band = [(x30, plot.top), (plot.right, plot.top), (plot.right, plot.bottom), (x30, plot.bottom)]
    c.polygon(band, fill=YEL_BG)
    c.text((x30 + plot.right) / 2, plot.top + 14, "emisiones radiadas (desde 30 MHz)",
           TextStyle(size=SMALL_SIZE, color=YEL))
    y_ticks = ticks(range(int(DB_MIN), int(DB_MAX) + 1, 20))
    plot.frame(c, decades(F_MIN, F_MAX, "MHz"), y_ticks, "frecuencia (escala logarítmica)",
              "amplitud (dB\N{MICRO SIGN}V)", y_label_at=(0, -14))
    lines = [(n * FREQ / 1e6, harmonic(n)) for n in range(1, int(F_MAX * 1e6 / FREQ) + 1, 2)]
    plot.stems(c, lines, color=BLUE)
    freqs = [10 ** (k / 50) for k in range(0, 151)]
    plot.curve(c, [(f, envelope(f * 1e6)) for f in freqs], color=MUTE, dashed=True)
    corner = 1 / (math.pi * RISE) / 1e6
    c.line([plot.px(corner, DB_MIN), plot.px(corner, envelope(corner * 1e6))], color=MUTE,
           dashed=True)
    label = f"esquina de los flancos: {corner:.0f} MHz"
    w = text_width(label, SMALL_SIZE)
    c.backdrop(plot.x(corner) - 8 - w, plot.y(50) - 9, w + 4, 18, radius=3)
    c.text(plot.x(corner) - 6, plot.y(50), f"esquina de los flancos: {corner:.0f} MHz",
           TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))
    left = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(plot.x(9), plot.y(134), "8 MHz: 130 dB\N{MICRO SIGN}V",
           TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))
    c.text(plot.x(1.2), plot.y(122), "envolvente", left)
    return c.render()
