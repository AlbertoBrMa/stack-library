"""Capítulo 23: mil puntos al azar en el cuadrado unidad para estimar π con el cuarto de círculo."""

import math
import random
from typing import Final

from figures.calc_common import arc_points
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

SIZE: Final = 400.0
PLOT: Final = Plot(50.0, 50.0, 300.0, 300.0, (0.0, 1.0), (0.0, 1.0))
POINTS: Final = 1000
SEED: Final = 23
DOT_R: Final = 2.0
ARC_STEPS: Final = 90
CAPTION_Y: Final = 14.0


def samples() -> list[tuple[float, float]]:
    rng = random.Random(SEED)  # noqa: S311 - puntos de una figura, no criptografía
    return [(rng.random(), rng.random()) for _ in range(POINTS)]


def draw() -> str:
    c = Canvas(SIZE, SIZE)
    PLOT.frame(c, ticks((0, 0.5, 1)), ticks((0.5, 1)), "x", "y")
    c.line([PLOT.px(PLOT.x_range[1], 0.0), PLOT.px(1.0, 1.0), PLOT.px(0.0, 1.0)], color=INK)
    inside = 0
    for x, y in samples():
        hit = x * x + y * y <= 1
        inside += hit
        c.circle(*PLOT.px(x, y), DOT_R, fill=BLUE if hit else YEL)
    quarter = arc_points(1.0, 0.0, math.pi / 2, ARC_STEPS)
    c.line([PLOT.px(x, y) for x, y in quarter], color=INK)
    estimate = 4 * inside / POINTS
    text = f"{inside} de {POINTS} dentro: π ≈ 4·{inside}/{POINTS} = {decimal(estimate)}"
    c.backdrop(PLOT.left, CAPTION_Y - 9, PLOT.width, 18, radius=3)
    c.text(PLOT.left + PLOT.width / 2, CAPTION_Y, text, TextStyle(size=SMALL_SIZE, color=INK))
    return c.render()
