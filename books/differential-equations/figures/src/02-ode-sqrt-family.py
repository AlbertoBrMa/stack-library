"""Capítulo 2: soluciones de y' = √|y| desde y(0) = 0 que despegan en instantes distintos."""

from functools import partial
from typing import Final

from figures.ode_plot import trajectory
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 360.0
T_END: Final = 4.0
PLOT: Final = Plot(60.0, 30.0, 460.0, 260.0, (0.0, T_END), (0.0, 4.0))
LABEL_DX: Final = 0.05
ZERO_DY: Final = -0.12
TAKEOFFS: Final = (0.0, 1.0, 2.0, 3.0)
STEPS: Final = 160
CURVE_W: Final = 2.5


def takeoff(t: float, c0: float) -> float:
    return 0.0 if t <= c0 else (t - c0) ** 2 / 4


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(5)), ticks(range(5)), "t", "y")
    for c0 in TAKEOFFS:
        color = BLUE if c0 == TAKEOFFS[0] else MUTE
        points = sample(partial(takeoff, c0=c0), 0.0, T_END, STEPS)
        trajectory(c, PLOT, points, color=color, width=CURVE_W)
        PLOT.note(c, T_END + LABEL_DX, takeoff(T_END, c0), f"c = {decimal(c0)}", color=color)
    trajectory(c, PLOT, [(0.0, 0.0), (T_END, 0.0)], color=INK, width=CURVE_W)
    PLOT.note(c, T_END + LABEL_DX, ZERO_DY, "y = 0", color=INK)
    return c.render()
