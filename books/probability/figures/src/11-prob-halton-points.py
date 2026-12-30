"""Capítulo 11: 256 puntos al azar frente a los 256 primeros puntos de Halton."""

from typing import Final

from figures.calc_func import title
from figures.plot_axes import Plot, ticks
from figures.prob_limit_mc import halton_point
from figures.prob_plot import rng, scatter
from figures.style import BLUE, MUTE, THIN
from figures.svg import Canvas

POINTS: Final = 256
CELLS: Final = 16
SIZE: Final = 260
TICKS: Final = ticks([0, 0.5, 1], 1)


def grid(c: Canvas, ax: Plot) -> None:
    for k in range(1, CELLS):
        x = k / CELLS
        c.line([ax.px(x, 0), ax.px(x, 1)], color=MUTE, width=THIN / 3)
        c.line([ax.px(0, x), ax.px(1, x)], color=MUTE, width=THIN / 3)


def panel(c: Canvas, top: float, points: list[tuple[float, float]], name: str, color: str) -> None:
    ax = Plot(120, top, SIZE, SIZE, (0.0, 1.0), (0.0, 1.0))
    grid(c, ax)
    ax.frame(c, TICKS, TICKS, "", "")
    scatter(c, ax, points, color=color, radius=2.4)
    title(c, 120, top - 18, name)


def draw() -> str:
    azar = rng()
    random_points = [(azar.random(), azar.random()) for _ in range(POINTS)]
    halton = [(p[0], p[1]) for p in (halton_point(k, 2) for k in range(1, POINTS + 1))]
    c = Canvas(500, 660)
    panel(c, 40, random_points, f"{POINTS} puntos al azar", MUTE)
    panel(c, 370, halton, f"{POINTS} puntos de Halton (bases 2 y 3)", BLUE)
    return c.render()
