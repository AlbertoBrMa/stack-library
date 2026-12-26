"""Capítulo 10: Bode de un segundo orden con ωn = 1 rad/s y cinco amortiguamientos."""

import math

from figures.plot_axes import Plot, decades, decimal, logspace, ticks
from figures.sig_laplace import Response, draw_bode
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

FREQS = logspace(0.1 / (2 * math.pi), 10 / (2 * math.pi), 400)
CURVES = ((0.1, MUTE), (0.3, YEL), (0.5, BLUE), (0.707, INK), (1.0, INK))
ZETA = "\N{GREEK SMALL LETTER ZETA}"


def second_order(zeta: float) -> Response:
    return lambda s: 1 / (s * s + 2 * zeta * s + 1)


def draw() -> str:
    c = Canvas(640, 600)
    lo, hi = FREQS[0], FREQS[-1]
    x_ticks = [(f / (2 * math.pi), text) for f, text in decades(0.1, 10)]
    x_ticks = [(f, f"{decimal(f * 2 * math.pi)} rad/s") for f, _ in x_ticks]
    mag = Plot(80, 40, 500, 220, (lo, hi), (-40, 20), x_log=True)
    mag.frame(c, x_ticks, ticks(range(-40, 21, 20), unit="dB"), "", "módulo", x_grid=True)
    phase = Plot(80, 330, 500, 200, (lo, hi), (-180, 0), x_log=True)
    phase.frame(c, x_ticks, ticks(range(-180, 1, 45), unit="°"), "pulsación", "fase", x_grid=True)
    wn = 1 / (2 * math.pi)
    mag.curve(c, [(lo, 0), (wn, 0), (hi, -40)], color=MUTE, dashed=True)
    for zeta, color in CURVES:
        draw_bode(c, mag, phase, second_order(zeta), FREQS, color=color, dashed=zeta == 1.0)
    mag.label(c, wn * 1.15, 14, f"{ZETA} = 0,1", MUTE)
    mag.label(c, wn * 1.25, 5.5, f"{ZETA} = 0,3", YEL)
    mag.label(c, lo * 1.3, -8, f"{ZETA} = 0,5, 0,707 y 1 (discontinua)", INK)
    phase.label(c, wn * 1.12, -30, f"{ZETA} = 0,1: casi un salto", MUTE)
    return c.render()
