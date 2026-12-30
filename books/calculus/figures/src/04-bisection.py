"""Capítulo 4: cinco pasos de la bisección para cos x = x, cada uno con la mitad del intervalo."""

import math
from typing import Final

from figures.calc_func import origin_axes
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

STEPS: Final = 5
BAR_H: Final = 16.0
BAR_GAP: Final = 10.0
BARS_TOP: Final = 270.0
ROOT_ITERATIONS: Final = 60
LABEL_GAP: Final = 14.0


def f(x: float) -> float:
    return math.cos(x) - x


def intervals(a: float, b: float, count: int) -> list[tuple[float, float]]:
    found = [(a, b)]
    for _ in range(count - 1):
        m = (a + b) / 2
        a, b = (a, m) if f(a) * f(m) <= 0 else (m, b)
        found.append((a, b))
    return found


def draw() -> str:
    c = Canvas(680, BARS_TOP + STEPS * (BAR_H + BAR_GAP) + 10)
    ax = Plot(60, 30, 440, 200, (0.0, 1.0), (-0.6, 1.1))
    origin_axes(ax, c, ticks((0.25, 0.5, 0.75, 1)), ticks((-0.5, 0.5, 1)))
    ax.function(c, f, color=INK)
    root = intervals(0.0, 1.0, ROOT_ITERATIONS)[-1][0]
    x_root = ax.x(root)
    c.line([(x_root, ax.top), (x_root, c.height - 5)], color=MUTE, width=1.0, dashed=True)
    style = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    for k, (a, b) in enumerate(intervals(0.0, 1.0, STEPS)):
        y = BARS_TOP + k * (BAR_H + BAR_GAP)
        c.polygon([(ax.x(a), y), (ax.x(b), y), (ax.x(b), y + BAR_H), (ax.x(a), y + BAR_H)],
                  fill=BLUE_BG, stroke=BLUE)
        text = f"paso {k}: [{decimal(a)}; {decimal(b)}]"
        c.text(ax.right + LABEL_GAP, y + BAR_H / 2, text, style)
    ax.label(c, 0.06, -0.35, f"raíz ≈ {decimal(round(root, 4))}", BLUE)
    return c.render()
