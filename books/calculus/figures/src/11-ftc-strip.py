"""Capítulo 11: la franja de área entre x y x + h en la demostración del teorema fundamental."""

from typing import Final

from figures.calc_common import shade_under
from figures.plot_axes import Plot
from figures.style import BLUE, BLUE_BG, INK, MUTE, THIN, YEL
from figures.svg import Canvas, TextStyle

A: Final = 0.5
X: Final = 2.6
H: Final = 0.7
X_END: Final = 4.0
BASE: Final = 0.6
GROWTH: Final = 0.18


def f(x: float) -> float:
    return BASE + GROWTH * x * x


def marks(c: Canvas, ax: Plot) -> None:
    style = TextStyle(size=12, color=MUTE)
    for value, text in ((A, "a"), (X, "x"), (X + H, "x + h")):
        c.line([(ax.x(value), ax.bottom), (ax.x(value), ax.bottom + 5)], color=MUTE, width=THIN)
        c.text(ax.x(value), ax.bottom + 16, text, style)


def draw() -> str:
    c = Canvas(600, 320)
    ax = Plot(30, 30, 420, 240, (0.0, X_END), (0.0, 3.6))
    shade_under(ax, c, f, (A, X), fill=BLUE_BG)
    shade_under(ax, c, f, (X, X + H), fill=BLUE)
    for level, color in ((f(X), INK), (f(X + H), YEL)):
        ax.curve(c, [(X, level), (X + H, level)], color=color, width=2)
    ax.curve(c, [(0.0, 0.0), (X_END, 0.0)], color=INK, width=THIN)
    ax.function(c, f, color=INK)
    marks(c, ax)
    ax.note(c, (A + X) / 2, 0.6, "F(x)", color=BLUE, anchor="middle")
    ax.label(c, X + H + 0.05, 1.0, "F(x + h) \N{MINUS SIGN} F(x)", BLUE)
    ax.label(c, 0.6, f(X + H) + 0.1, "M·h: rectángulo alto", YEL)
    ax.label(c, 0.6, f(X) - 0.05, "m·h: rectángulo bajo", INK)
    ax.curve(c, [(1.95, f(X + H) + 0.1), (X, f(X + H))], color=YEL, width=THIN)
    ax.curve(c, [(1.95, f(X) - 0.05), (X, f(X))], color=INK, width=THIN)
    return c.render()


