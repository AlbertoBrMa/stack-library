"""Capítulo 14: la longitud de un periodo de seno aproximada con poligonales."""

import itertools
import math

from figures.calc_common import dots
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

COARSE = 2
FINE = 8
CURVE = 10_000           # segmentos con los que se mide la propia curva
PI_TICKS = [(0.0, "0"), (math.pi / 2, "π/2"), (math.pi, "π"), (3 * math.pi / 2, "3π/2"),
            (2 * math.pi, "2π")]


def length(points: list[tuple[float, float]]) -> float:
    """Longitud de la poligonal que une los puntos."""
    return sum(math.dist(p, q) for p, q in itertools.pairwise(points))


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(80, 40, 520, 220, (0, 2 * math.pi), (-1.2, 1.2))
    ax.frame(c, PI_TICKS, ticks([-1, 0, 1]), "x", "y = sin x")
    ax.function(c, math.sin, color=BLUE)
    coarse = sample(math.sin, 0, 2 * math.pi, COARSE)
    ax.curve(c, coarse, color=MUTE, dashed=True)
    fine = sample(math.sin, 0, 2 * math.pi, FINE)
    ax.curve(c, fine, color=YEL)
    dots(ax, c, fine, color=YEL)
    dots(ax, c, coarse, color=MUTE)
    curve = length(sample(math.sin, 0, 2 * math.pi, CURVE))
    ax.label(c, 3.3, 0.35, f"{COARSE} segmentos: 2π ≈ {decimal(length(coarse), 2)}", MUTE)
    ax.label(c, 0.15, -0.45, f"{FINE} segmentos: {decimal(length(fine), 2)}", YEL)
    ax.label(c, 0.15, -0.75, f"la curva: {decimal(curve, 2)}", BLUE)
    return c.render()
