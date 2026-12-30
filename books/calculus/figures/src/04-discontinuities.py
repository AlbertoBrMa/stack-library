"""Capítulo 4: los cuatro tipos de discontinuidad (evitable, salto, infinita y oscilante)."""

import math
from typing import Final

from figures.calc_common import clipped, dot
from figures.calc_func import AxisNames, origin_axes, title
from figures.calc_model_rc import I0_MA, rc_current_ma
from figures.plot_axes import Plot
from figures.style import BLUE
from figures.svg import Canvas

PANEL_W: Final = 300.0
PANEL_H: Final = 200.0
GAP: Final = 20.0
NO_NAMES: Final = AxisNames("", "")
POLE_GAP: Final = 0.08
OSCILLATION_START: Final = 0.004
OSCILLATION_STEPS: Final = 4000


def frame(c: Canvas, col: int, row: int, name: str, x_span: tuple[float, float],
          y_span: tuple[float, float]) -> Plot:
    left, top = col * (PANEL_W + GAP), row * (PANEL_H + GAP)
    title(c, left + 10, top + 14, name)
    ax = Plot(left + 20, top + 40, PANEL_W - 50, PANEL_H - 60, x_span, y_span)
    origin_axes(ax, c, [], [], NO_NAMES)
    return ax


def removable(c: Canvas) -> None:
    name = "evitable: (x² \N{MINUS SIGN} 1)/(x \N{MINUS SIGN} 1)"
    ax = frame(c, 0, 0, name, (-1.5, 3.0), (-0.8, 4.0))
    clipped(ax, c, lambda x: x + 1, *ax.x_range, color=BLUE)
    dot(ax, c, 1.0, 2.0, hollow=True, color=BLUE)


def jump(c: Canvas) -> None:
    ax = frame(c, 1, 0, "salto: corriente del RC", (-2.0, 4.0), (-0.1, 0.6))
    ax.curve(c, [(-2.0, 0.0), (0.0, 0.0)], color=BLUE)
    clipped(ax, c, rc_current_ma, 0.0, 4.0, color=BLUE)
    dot(ax, c, 0.0, 0.0, hollow=True, color=BLUE)
    dot(ax, c, 0.0, I0_MA, color=BLUE)


def infinite(c: Canvas) -> None:
    ax = frame(c, 0, 1, "infinita: 1/x", (-3.0, 3.0), (-6.0, 6.0))
    for a, b in ((-3.0, -POLE_GAP), (POLE_GAP, 3.0)):
        clipped(ax, c, lambda x: 1 / x, a, b, color=BLUE)


def inverse_sine(x: float) -> float:
    return math.sin(1 / x)


def oscillating(c: Canvas) -> None:
    ax = frame(c, 1, 1, "oscilante: sin(1/x)", (-0.6, 0.6), (-1.3, 1.3))
    for a, b in ((-0.6, -OSCILLATION_START), (OSCILLATION_START, 0.6)):
        clipped(ax, c, inverse_sine, a, b, color=BLUE, steps=OSCILLATION_STEPS)


def draw() -> str:
    c = Canvas(2 * PANEL_W + GAP, 2 * PANEL_H + GAP)
    removable(c)
    jump(c)
    infinite(c)
    oscillating(c)
    return c.render()
