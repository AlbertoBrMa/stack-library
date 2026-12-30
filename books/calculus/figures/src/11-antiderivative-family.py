"""Capítulo 11: la familia de primitivas G(x) + C de f(x) = x² - 1."""

from collections.abc import Callable
from typing import Final

from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

CONSTANTS: Final = (-1, 0, 1, 2, 3)
X0: Final = 1.5
SPAN: Final = 0.35
X_RANGE: Final = (-2.0, 2.0)
LABEL_X: Final = -0.3
LABEL_LIFT: Final = 0.3


def g(x: float) -> float:
    return x**3 / 3 - x


def f(x: float) -> float:
    return x * x - 1


def shifted(constant: float) -> Callable[[float], float]:
    return lambda x: g(x) + constant


def draw() -> str:
    c = Canvas(560, 360)
    ax = Plot(70, 30, 440, 270, X_RANGE, (-2.0, 4.5))
    ax.frame(c, ticks((-2, -1, 0, 1, 2)), ticks((-2, 0, 2, 4)), "x", "G(x) + C", x_grid=True)
    for constant in CONSTANTS:
        color = BLUE if constant == 0 else MUTE
        ax.function(c, shifted(constant), color=color)
        y0, slope = g(X0) + constant, f(X0)
        ax.curve(c, [(X0 - SPAN, y0 - slope * SPAN), (X0 + SPAN, y0 + slope * SPAN)],
                 color=color, width=3)
        ax.label(c, LABEL_X, g(LABEL_X) + constant + LABEL_LIFT, f"C = {decimal(constant)}",
                 color)
    ax.label(c, -1.95, 4.3, f"en x = 1,5 todas tienen pendiente f(1,5) = {decimal(f(X0))}", BLUE)
    return c.render()
