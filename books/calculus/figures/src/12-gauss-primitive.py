"""Capítulo 12: la campana de Gauss y su función acumulada (√π/2)·erf(x)."""

import math
from typing import Final

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas

X_SPAN: Final = 3.0
LIMIT: Final = math.sqrt(math.pi) / 2


def bell(x: float) -> float:
    return math.exp(-x * x)


def accumulated(x: float) -> float:
    return LIMIT * math.erf(x)


def draw() -> str:
    c = Canvas(600, 330)
    ax = Plot(80, 30, 480, 230, (-X_SPAN, X_SPAN), (-1.0, 1.1))
    ax.frame(c, ticks((-3, -2, -1, 0, 1, 2, 3)), ticks((-1, -0.5, 0, 0.5, 1)), "x", "")
    for level in (LIMIT, -LIMIT):
        ax.curve(c, [(-X_SPAN, level), (X_SPAN, level)], color=BLUE, dashed=True, width=THIN)
    ax.function(c, bell, color=INK)
    ax.function(c, accumulated, color=BLUE)
    ax.label(c, 0.35, 1.0, "e^(\N{MINUS SIGN}x²)", INK)
    ax.label(c, 1.0, 0.62, "(√π/2)·erf(x) = ∫₀ˣ e^(\N{MINUS SIGN}t²) dt", BLUE)
    ax.label(c, -2.9, -0.78, "\N{MINUS SIGN}√π/2 ≈ \N{MINUS SIGN}0,886", MUTE)
    return c.render()
