"""Capítulo 11: sorteo directo frente a sorteo por importancia para el suceso raro del divisor."""

import random
from typing import Final

from figures.plot_axes import Plot, spaced, ticks
from figures.prob_limit_mc import DESIGN_POINT, failure_boundary
from figures.prob_limit_model import NORMAL_SIGMA
from figures.prob_plot import rng, scatter
from figures.style import BLUE, MUTE, YEL, YEL_BG
from figures.svg import Canvas

SPAN: Final = (-0.02, 0.02)
DIRECT: Final = 2000
PER_CORNER: Final = 1000
STEPS: Final = 100
TICKS: Final = [(v / 100, f"{v} %".replace("-", "\N{MINUS SIGN}")) for v in (-2, -1, 0, 1, 2)]


def cloud(azar: random.Random, n: int, centre: tuple[float, float]) -> list[tuple[float, float]]:
    return [(centre[0] + azar.gauss(0, NORMAL_SIGMA), centre[1] + azar.gauss(0, NORMAL_SIGMA))
            for _ in range(n)]


def shade(c: Canvas, ax: Plot, upper: bool) -> None:
    """La zona de fallo, recortada a la ventana: por encima del borde alto o por debajo del bajo."""
    lo, hi = SPAN
    edge = [(e1, min(max(failure_boundary(e1, upper), lo), hi)) for e1 in spaced(lo, hi, STEPS)]
    corner = [(hi, hi), (lo, hi)] if upper else [(hi, lo), (lo, lo)]
    c.polygon([ax.px(x, y) for x, y in edge + corner], fill=YEL_BG, stroke=YEL)


def draw() -> str:
    azar = rng()
    c = Canvas(500, 480)
    ax = Plot(80, 30, 400, 400, SPAN, SPAN)
    for upper in (True, False):
        shade(c, ax, upper)
    ax.frame(c, ticks([]) + TICKS, TICKS, "desviación de R₁, e₁", "desviación de R₂, e₂")
    scatter(c, ax, cloud(azar, DIRECT, (0.0, 0.0)), color=MUTE, radius=1.3)
    for sign in (1, -1):
        centre = (sign * DESIGN_POINT[0], sign * DESIGN_POINT[1])
        scatter(c, ax, cloud(azar, PER_CORNER, centre), color=BLUE, radius=1.3)
    return c.render()
