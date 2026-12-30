"""Capítulo 13: punto medio, trapecio y Simpson con los mismos cuatro trozos."""

import math
from typing import Final

from figures.calc_integ import Rule, pieces
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK
from figures.svg import Canvas

WIDTH: Final = 600.0
PANEL_H: Final = 190.0
X_END: Final = 4.0
PIECES: Final = 4
MEAN: Final = 1.2
SWING: Final = 0.8
RATE: Final = 1.4
GROWTH: Final = 0.08
PANELS: Final[tuple[tuple[Rule, str], ...]] = (
    ("mid", "punto medio: rectángulos"),
    ("trap", "trapecio: rectas"),
    ("simpson", "Simpson: parábolas"),
)


def wave(x: float) -> float:
    return MEAN + SWING * math.sin(RATE * x) + GROWTH * x * x


def panel(c: Canvas, top: float, rule: Rule, title: str) -> None:
    ax = Plot(70, top + 30, 500, 120, (0.0, X_END), (0.0, 2.6))
    ax.frame(c, ticks(range(5)), ticks((0, 1, 2)), "", "f(x)", tick_gap=14)
    pieces(c, ax, wave, 0.0, X_END, PIECES, rule)
    ax.function(c, wave, color=INK)
    ax.label(c, 2.55, 2.45, title, BLUE)


def draw() -> str:
    c = Canvas(WIDTH, PANEL_H * len(PANELS))
    for row, (rule, title) in enumerate(PANELS):
        panel(c, row * PANEL_H, rule, title)
    return c.render()
