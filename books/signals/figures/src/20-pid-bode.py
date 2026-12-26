"""Capítulo 20: el Bode del PID estándar con la derivada filtrada."""

import cmath
import math

from figures.plot_axes import Plot, decades, decimal, logspace, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WS = logspace(1e-4, 10, 300)


def pid(w: float) -> complex:
    s = 1j * w
    return 4.0 * (1 + 1 / (120.0 * s) + 10.0 * s / (1 + s))


def draw() -> str:
    c = Canvas(640, 560)
    unit = "rad/s"
    mag = Plot(80, 40, 510, 200, (1e-4, 10), (0, 50), x_log=True)
    mag.frame(c, decades(1e-4, 10, unit), ticks(range(0, 51, 10), unit="dB"),
              "frecuencia", "ganancia", x_grid=True)
    mag.function(c, lambda w: 20 * math.log10(abs(pid(w))), WS, color=BLUE)
    phase = Plot(80, 320, 510, 180, (1e-4, 10), (-90, 90), x_log=True)
    phase.frame(c, decades(1e-4, 10, unit), [(v, f"{decimal(v)}°") for v in range(-90, 91, 45)],
                "frecuencia", "fase", x_grid=True)
    phase.function(c, lambda w: math.degrees(cmath.phase(pid(w))), WS, color=BLUE)
    for w, text in ((1 / 120, "1/Ti"), (0.1, "1/Td"), (1.0, "N/Td")):
        mag.label(c, w, 46, text, MUTE)
    mag.label(c, 2e-4, 6, "integrador: \N{MINUS SIGN}20 dB/década", INK)
    mag.label(c, 1.5, 38, "Kp·(1 + N)", INK)
    return c.render()
