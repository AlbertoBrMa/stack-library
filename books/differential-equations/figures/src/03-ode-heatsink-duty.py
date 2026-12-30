"""Capítulo 3: el disipador con la resistencia encendida y apagada cada 120 s, desde 25 °C."""

import math
from typing import Final

from figures.ode_first_model import AMBIENT_C, HEATSINK_POWER, HEATSINK_RTH
from figures.ode_model_ref import THERMAL_TAU1
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 360.0
HALF_PERIOD: Final = 120.0
CYCLES: Final = 15
PLOT: Final = Plot(60.0, 30.0, 500.0, 260.0, (0.0, 2 * HALF_PERIOD * CYCLES), (20.0, 60.0))
POINTS_PER_HALF: Final = 12
CURVE_W: Final = 2.0
LABEL_T: Final = 2900.0
LABEL_GAP: Final = 2.3
HOT: Final = AMBIENT_C + HEATSINK_POWER * HEATSINK_RTH


def periodic_bounds() -> tuple[float, float]:
    """Mínimo y máximo del régimen periódico (encendido y apagado iguales)."""
    mean = (HOT + AMBIENT_C) / 2
    swing = (HOT - AMBIENT_C) / 2 * math.tanh(HALF_PERIOD / (2 * THERMAL_TAU1))
    return steady(mean - swing), steady(mean + swing)


def history() -> list[tuple[float, float]]:
    points = [(0.0, AMBIENT_C)]
    start = AMBIENT_C
    for k in range(2 * CYCLES):
        target = HOT if k % 2 == 0 else AMBIENT_C
        t0 = k * HALF_PERIOD
        for s in spaced(0.0, HALF_PERIOD, POINTS_PER_HALF)[1:]:
            value = target + (start - target) * math.exp(-s / THERMAL_TAU1)
            points.append((t0 + s, steady(value)))
        start = points[-1][1]
    return points


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    end = 2 * HALF_PERIOD * CYCLES
    PLOT.frame(c, ticks(range(0, 3601, 600), unit="s"), ticks(range(20, 61, 10), unit="°C"),
               "tiempo", "temperatura del disipador")
    for bound, side in zip(periodic_bounds(), (-1, 1), strict=True):
        PLOT.curve(c, [(0.0, bound), (end, bound)], color=MUTE, dashed=True)
        PLOT.label(c, LABEL_T, bound + side * LABEL_GAP, f"{decimal(bound, 2)} °C", MUTE)
    PLOT.curve(c, history(), color=BLUE, width=CURVE_W)
    return c.render()
