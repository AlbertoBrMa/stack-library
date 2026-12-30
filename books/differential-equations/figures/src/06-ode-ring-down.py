"""Capítulo 6: el electrolítico golpeado, medido con ruido; los picos y la envolvente ajustada."""

import math
from typing import Final

from figures.calc_common import dot
from figures.ode_osc_model import (
    RING_RATE,
    RING_THRESHOLD_UM,
    RING_WINDOW,
    line_fit,
    peaks,
    ring_down,
)
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

MS: Final = 1e3
PLOT: Final = Plot(60.0, 30.0, 560.0, 240.0, (0.0, 200.0), (-60.0, 60.0))


def _envelope() -> tuple[float, float]:
    """Pendiente (por segundo) y ordenada del logaritmo de los picos frente al tiempo."""
    x = ring_down()
    found = peaks(x, RING_THRESHOLD_UM, RING_WINDOW)
    return line_fit([n / RING_RATE for n in found], [math.log(x[n]) for n in found])


def draw() -> str:
    c = Canvas(660.0, 325.0)
    PLOT.frame(c, ticks((0, 50, 100, 150, 200)), ticks((-60, -30, 0, 30, 60)),
               "t (ms)", "desplazamiento (μm)")
    x = ring_down()
    PLOT.curve(c, [(n / RING_RATE * MS, steady(v)) for n, v in enumerate(x)], color=BLUE,
               width=THIN)
    slope, intercept = _envelope()
    times = spaced(0.0, 200.0, 200)
    for sign in (1.0, -1.0):
        curve = [(t, sign * steady(math.exp(intercept + slope * t / MS))) for t in times]
        PLOT.curve(c, curve, color=YEL, dashed=True)
    for n in peaks(x, RING_THRESHOLD_UM, RING_WINDOW):
        dot(PLOT, c, n / RING_RATE * MS, steady(x[n]), color=INK)
    PLOT.note(c, 105.0, -34.0, "picos usados en el ajuste (●)", color=INK)
    PLOT.note(c, 105.0, -44.0, "envolvente ajustada (- -)", color=YEL)
    PLOT.note(c, 105.0, -54.0, f"umbral: {RING_THRESHOLD_UM:g} μm", color=MUTE)
    return c.render()
