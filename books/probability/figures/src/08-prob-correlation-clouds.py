"""Capítulo 8: cuatro nubes de puntos con distintas correlaciones, y una parábola con rho ≈ 0."""

import math
import random
from typing import Final

from figures.calc_func import title
from figures.plot_axes import Plot, ticks
from figures.prob_plot import rng, scatter
from figures.svg import Canvas

POINTS: Final = 300
SPAN: Final = (-3.0, 3.0)
SIZE: Final = 220
HALF_WIDTH: Final = math.sqrt(3)        # X uniforme de varianza 1
TICKS: Final = ticks([-3, 0, 3])


def bivariate(rho: float, azar: random.Random) -> list[tuple[float, float]]:
    out = []
    for _ in range(POINTS):
        z1, z2 = azar.gauss(0, 1), azar.gauss(0, 1)
        out.append((z1, rho * z1 + math.sqrt(1 - rho * rho) * z2))
    return out


def parabola(azar: random.Random) -> list[tuple[float, float]]:
    """Y = X² - 1 con X uniforme en [-√3, √3]: media 0 y Cov(X, Y) = 0."""
    xs = [azar.uniform(-HALF_WIDTH, HALF_WIDTH) for _ in range(POINTS)]
    return [(x, x * x - 1) for x in xs]


def draw() -> str:
    azar = rng()
    panels = [
        ("ρ = 0,9", bivariate(0.9, azar)),  # noqa: RUF001
        ("ρ = 0", bivariate(0.0, azar)),  # noqa: RUF001
        ("ρ = −0,6", bivariate(-0.6, azar)),  # noqa: RUF001
        ("Y = X² − 1: ρ ≈ 0", parabola(azar)),  # noqa: RUF001
    ]
    c = Canvas(620, 600)
    for k, (name, points) in enumerate(panels):
        left, top = 60 + (k % 2) * 300, 40 + (k // 2) * 290
        ax = Plot(left, top, SIZE, SIZE, SPAN, SPAN)
        ax.frame(c, TICKS, TICKS, "x", "")
        scatter(c, ax, points)
        title(c, left, top - 20, name)
    return c.render()
