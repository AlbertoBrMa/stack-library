"""Capítulo 4: el juego de ε y δ, con la banda alrededor de L y la franja alrededor de a."""

import math
from typing import Final

from figures.calc_common import clipped, dot
from figures.plot_axes import Plot, sample, spaced
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL, YEL_BG
from figures.svg import Canvas

A: Final = 2.0
EPS: Final = 0.6
DELTA: Final = 0.5
CHECK_STEPS: Final = 200
X_SPAN: Final = (0.0, 4.0)
Y_SPAN: Final = (0.0, 4.0)
TICK_GAP: Final = 6.0


def f(x: float) -> float:
    return 1.0 + 0.9 * x + 0.25 * math.sin(2.0 * x)


class DeltaTooWideError(ValueError):
    def __init__(self) -> None:
        super().__init__("con ese δ, la curva se sale de la banda de ε")


def checked_delta() -> float:
    """El δ de la figura, después de comprobar que su tramo de curva cabe en la banda."""
    xs = spaced(A - DELTA, A + DELTA, CHECK_STEPS)
    if any(abs(f(x) - f(A)) >= EPS for x in xs):
        raise DeltaTooWideError
    return DELTA


def bands(c: Canvas, ax: Plot, d: float) -> None:
    level = f(A)
    c.polygon([ax.px(X_SPAN[0], level - EPS), ax.px(X_SPAN[1], level - EPS),
               ax.px(X_SPAN[1], level + EPS), ax.px(X_SPAN[0], level + EPS)],
              fill=YEL_BG, opacity=0.8)
    c.polygon([ax.px(A - d, Y_SPAN[0]), ax.px(A + d, Y_SPAN[0]),
               ax.px(A + d, Y_SPAN[1]), ax.px(A - d, Y_SPAN[1])], fill=BLUE_BG, opacity=0.8)
    for y in (level - EPS, level + EPS):
        ax.curve(c, [(X_SPAN[0], y), (X_SPAN[1], y)], color=YEL, dashed=True)
    for x in (A - d, A + d):
        ax.curve(c, [(x, Y_SPAN[0]), (x, Y_SPAN[1])], color=BLUE, dashed=True)


def labels(c: Canvas, ax: Plot, d: float) -> None:
    level = f(A)
    minus = "\N{MINUS SIGN}"
    for y, text in ((level - EPS, f"L {minus} ε"), (level, "L"), (level + EPS, "L + ε")):
        ax.note(c, X_SPAN[0] - 0.06, y, text, color=YEL if text != "L" else INK, anchor="end")
    for x, text in ((A - d, f"a {minus} δ"), (A, "a"), (A + d, "a + δ")):
        px, py = ax.px(x, Y_SPAN[0])
        c.line([(px, py), (px, py + TICK_GAP)], color=MUTE, width=1.0)
        c.text(px, py + TICK_GAP + 10, text)


def draw() -> str:
    c = Canvas(540, 400)
    ax = Plot(80, 20, 420, 330, X_SPAN, Y_SPAN)
    d = checked_delta()
    bands(c, ax, d)
    c.line([(ax.left, ax.top), (ax.left, ax.bottom), (ax.right, ax.bottom)], color=INK, width=1.0)
    clipped(ax, c, f, *X_SPAN, color=MUTE)
    ax.curve(c, sample(f, A - d, A + d, 60), color=BLUE)
    dot(ax, c, A, f(A), hollow=True)
    labels(c, ax, d)
    return c.render()
