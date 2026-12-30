"""Capítulo 14: la senoidal de la red y su cuadrado, con la media del cuadrado."""

import math

from figures.calc_common import SHADE_OPACITY, shade_under
from figures.calc_func_model import MAINS_HZ, MAINS_PEAK_V, mains
from figures.calc_labels import grouped
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL, YEL_BG
from figures.svg import Canvas

PEAK = MAINS_PEAK_V
MS = 1e-3
PERIOD_MS = 1 / MAINS_HZ / MS
SQUARE_PEAK = PEAK * PEAK
MEAN_SQUARE = SQUARE_PEAK / 2
TIME_TICKS = ticks([0, 5, 10, 15, 20], unit="ms")
SQUARE_TICKS = [(0.0, "0 V²"), (MEAN_SQUARE, f"{grouped(MEAN_SQUARE, 1)} V²"),
                (SQUARE_PEAK, f"{grouped(SQUARE_PEAK)} V²")]
PEAK_TEXT = decimal(PEAK)


def v(t_ms: float) -> float:
    return mains(t_ms * MS)


def square(t_ms: float) -> float:
    return v(t_ms) ** 2


def draw() -> str:
    c = Canvas(640, 500)
    top = Plot(110, 40, 500, 150, (0, PERIOD_MS), (-350, 350))
    top.frame(c, TIME_TICKS, ticks([-PEAK, 0, PEAK], unit="V"), "tiempo", "v(t)")
    top.function(c, v, color=BLUE)
    top.label(c, 12.2, 250, f"v = {PEAK_TEXT}·sin(2π·{decimal(MAINS_HZ)}·t)", BLUE)

    low = Plot(110, 290, 500, 150, (0, PERIOD_MS), (0, 120_000))
    low.frame(c, TIME_TICKS, SQUARE_TICKS, "tiempo", "v(t)²")
    shade_under(low, c, square, (0, PERIOD_MS), fill=YEL_BG, opacity=SHADE_OPACITY)
    low.function(c, square, color=YEL)
    low.curve(c, [(0, MEAN_SQUARE), (PERIOD_MS, MEAN_SQUARE)], color=MUTE, dashed=True)
    low.label(c, 7.6, 75_000, f"media de v²: {PEAK_TEXT}²/2", MUTE)
    rms = decimal(math.sqrt(MEAN_SQUARE), 1)
    low.label(c, 7.6, 30_000, f"√({PEAK_TEXT}²/2) ≈ {rms} V eficaces", BLUE)
    return c.render()
