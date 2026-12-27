"""Capítulo 2: f(n) = 3n² + 10n + 50 encerrada entre 3n² y 4n² a partir de n₀ = 14."""

from collections.abc import Callable

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

TOP = 6000
XS = [k / 10 for k in range(401)]


def f(n: float) -> float:
    return 3 * n * n + 10 * n + 50


def curve(ax: Plot, c: Canvas, g: Callable[[float], float], color: str, *,
          dashed: bool = False) -> None:
    ax.curve(c, [(n, g(n)) for n in XS if g(n) <= TOP], color=color, dashed=dashed)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 380, 270, (0, 40), (0, TOP))
    ax.frame(c, ticks(range(0, 41, 5)), ticks(range(0, TOP + 1, 1000)), "n", "operaciones")
    curve(ax, c, lambda n: 4 * n * n, BLUE, dashed=True)
    curve(ax, c, f, INK)
    curve(ax, c, lambda n: 3 * n * n, YEL, dashed=True)
    ax.curve(c, [(14, 0), (14, TOP)], color=MUTE, dashed=True, width=1.0)
    ax.note(c, 14.6, 5700, "n₀ = 14", color=MUTE)
    ax.note(c, 39.2, 6000, "4n²", color=BLUE)
    ax.note(c, 40.6, 5250, "f(n) = 3n² + 10n + 50", color=INK)
    ax.note(c, 40.6, 4800, "3n²", color=YEL)
    ax.note(c, 1, 1500, "aquí f > 4n²", color=MUTE)
    return c.render()
