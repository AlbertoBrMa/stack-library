"""Capítulo 2: campo de pendientes del RC con rampa, dv/dt = (t - v)/τ, con isoclinas."""

import math
from functools import partial
from typing import Final

from figures.em_fields import Grid
from figures.ode_model_ref import TAU_S
from figures.ode_plot import slope_field, steady, trajectory
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 400.0
T_SPAN: Final = (0.0, 5.0)
V_SPAN: Final = (-1.0, 5.0)
PLOT: Final = Plot(60.0, 30.0, 500.0, 300.0, T_SPAN, V_SPAN)
GRID: Final = Grid(0.25, 4.75, -0.75, 4.75, 12, 14)
ISOCLINES: Final = (0.0, 0.5)
STARTS: Final = ((0.0, BLUE), (4.0, YEL))
STEPS: Final = 120
CURVE_W: Final = 2.5


def ramp(t: float, v: float) -> float:
    return (t - v) / TAU_S


def solution(t: float, v0: float) -> float:
    """v(t) = t - τ + (v0 + τ)·e^(-t/τ)."""
    return steady(t - TAU_S + (v0 + TAU_S) * math.exp(-t / TAU_S))


def isocline(c: Canvas, slope: float) -> None:
    lag = slope * TAU_S
    trajectory(c, PLOT, [(T_SPAN[0], T_SPAN[0] - lag), (T_SPAN[1], T_SPAN[1] - lag)],
               color=MUTE, dashed=True)
    PLOT.label(c, 4.05, 4.05 - lag + 0.35, f"m = {decimal(slope)}", MUTE)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(6), unit="s"), ticks(range(-1, 6), unit="V"),
               "tiempo t (τ = 1 s)", "tensión v")
    slope_field(c, PLOT, ramp, GRID)
    for slope in ISOCLINES:
        isocline(c, slope)
    trajectory(c, PLOT, [(T_SPAN[0], -TAU_S), (T_SPAN[1], T_SPAN[1] - TAU_S)], color=INK,
               width=CURVE_W)
    PLOT.label(c, 3.3, 1.75, "v = t \N{MINUS SIGN} τ (m = 1)", INK)
    for v0, color in STARTS:
        points = sample(partial(solution, v0=v0), *T_SPAN, STEPS)
        trajectory(c, PLOT, points, color=color, width=CURVE_W)
    return c.render()
