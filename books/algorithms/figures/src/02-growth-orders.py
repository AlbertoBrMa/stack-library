"""Capítulo 2: los órdenes de crecimiento con el eje vertical logarítmico."""

import math
from collections.abc import Callable

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

TOP = 1e12
Y_TICKS = [(1.0, "1"), (1e3, "10³"), (1e6, "10⁶"), (1e9, "10⁹"), (1e12, "10¹²")]
XS = [1 + k * 0.5 for k in range(1999)]   # de 1 a 1000


def curve(ax: Plot, c: Canvas, g: Callable[[float], float], color: str, *,
          dashed: bool = False) -> None:
    ax.curve(c, [(n, max(g(n), 1.0)) for n in XS if g(n) <= TOP],
             color=color, dashed=dashed)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 290, (1, 1000), (1, TOP), y_log=True)
    ax.frame(c, ticks([1, 200, 400, 600, 800, 1000]), Y_TICKS, "n", "operaciones")
    ax.curve(c, [(1, 1e9), (1000, 1e9)], color=MUTE, dashed=True, width=1.0)
    ax.note(c, 560, 3e9, "10⁹: unos 20 s de Python puro", color=MUTE)
    curve(ax, c, lambda n: 1.0, MUTE)
    curve(ax, c, math.log2, INK, dashed=True)
    curve(ax, c, lambda n: n, INK)
    curve(ax, c, lambda n: n * math.log2(n), BLUE)
    curve(ax, c, lambda n: n * n, YEL)
    curve(ax, c, lambda n: 2.0**n, YEL, dashed=True)
    ax.label(c, 900, 1.6, "1", MUTE)
    ax.label(c, 880, 20, "log n", INK)
    ax.label(c, 900, 300, "n", INK)
    ax.label(c, 850, 25_000, "n log n", BLUE)
    ax.label(c, 880, 1.6e6, "n²", YEL)
    ax.label(c, 45, 3e10, "2ⁿ", YEL)
    return c.render()
