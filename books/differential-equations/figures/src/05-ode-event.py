"""Capítulo 5: el RC de referencia cruza 2/3 de la fuente entre dos pasos de RK4."""

import math
from typing import Final

from figures.calc_common import dot, dots
from figures.ode_model_ref import TAU_S, V_SOURCE
from figures.ode_plot import State, rk4_step, steady
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 360.0
STEP: Final = 0.25
STEPS: Final = 10
PLOT: Final = Plot(60.0, 30.0, 500.0, 260.0, (0.0, STEP * STEPS), (0.0, 5.0))
THRESHOLD: Final = V_SOURCE * 2 / 3
CROSSING: Final = steady(TAU_S * math.log(3))
CURVE_STEPS: Final = 100


def rc(_t: float, y: State) -> State:
    return ((V_SOURCE - y[0]) / TAU_S,)


def grid_points() -> list[tuple[float, float]]:
    points = [(0.0, 0.0)]
    y: State = (0.0,)
    for k in range(STEPS):
        y = rk4_step(rc, k * STEP, y, STEP)
        points.append(((k + 1) * STEP, steady(y[0])))
    return points


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    end = STEP * STEPS
    PLOT.frame(c, ticks((0.0, 0.5, 1.0, 1.5, 2.0, 2.5), unit="s"), ticks(range(6), unit="V"),
               f"tiempo t (τ = {decimal(TAU_S)} s)", "tensión del condensador")
    PLOT.curve(c, sample(lambda t: steady(V_SOURCE * (1 - math.exp(-t / TAU_S))), 0.0, end,
                         CURVE_STEPS), color=MUTE)
    PLOT.curve(c, [(0.0, THRESHOLD), (end, THRESHOLD)], color=INK, dashed=True)
    PLOT.label(c, 1.6, THRESHOLD - 0.35, "umbral: 2/3 · 5 V", INK)
    dots(PLOT, c, grid_points(), color=BLUE)
    PLOT.curve(c, [(CROSSING, 0.0), (CROSSING, THRESHOLD)], color=INK, dashed=True, width=1.0)
    dot(PLOT, c, CROSSING, THRESHOLD, color=INK, r=5.0)
    PLOT.label(c, CROSSING + 0.04, 1.0, f"t = ln 3 ≈ {decimal(CROSSING, 4)} s", INK)
    return c.render()
