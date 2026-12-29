"""Capítulo 3: curvas de nivel de dos colinas y el gradiente como flechas cuesta arriba."""

import math
from typing import Final

from figures.em_fields import Grid, contour, draw_contour
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 360.0
X_SPAN: Final = (-2.6, 2.6)
Y_SPAN: Final = (-1.6, 1.8)
BIG: Final = (-0.8, 0.0, 1.0, 1.0)      # centro x, centro y, altura, anchura
SMALL: Final = (1.1, 0.6, 0.6, 0.6)
LEVELS: Final = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
CONTOUR_GRID: Final = Grid(-2.6, 2.6, -1.6, 1.8, 105, 69)
ARROWS: Final = Grid(-2.4, 2.4, -1.4, 1.6, 17, 11)
H: Final = 1e-5
LONGEST_PX: Final = 30.0                # la flecha del gradiente más fuerte
SHORTEST_PX: Final = 11.0               # más cortas no se ven: se omiten


def hill(x: float, y: float, bump: tuple[float, float, float, float]) -> float:
    cx, cy, height, width = bump
    return height * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / width)


def height_map(x: float, y: float) -> float:
    return hill(x, y, BIG) + hill(x, y, SMALL)


def gradient(x: float, y: float) -> tuple[float, float]:
    dx = (height_map(x + H, y) - height_map(x - H, y)) / (2 * H)
    dy = (height_map(x, y + H) - height_map(x, y - H)) / (2 * H)
    return dx, dy


def gradient_arrows(c: Canvas, plot: Plot) -> None:
    """Flechas proporcionales al módulo, sin longitud mínima: se ve dónde es más empinado."""
    samples = [(x, y, gradient(x, y)) for x in ARROWS.xs() for y in ARROWS.ys()]
    top = max(math.hypot(gx, gy) for _, _, (gx, gy) in samples)
    for x, y, (gx, gy) in samples:
        size = math.hypot(gx, gy)
        length = LONGEST_PX * size / top
        if length < SHORTEST_PX:
            continue
        cx, cy = plot.px(x, y)
        ux, uy = gx / size * length / 2, -gy / size * length / 2
        c.arrow([(cx - ux, cy - uy), (cx + ux, cy + uy)], color=BLUE)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    plot = Plot(0, 0, WIDTH, HEIGHT, X_SPAN, Y_SPAN)
    for level in LEVELS:
        draw_contour(c, plot, contour(height_map, CONTOUR_GRID, level), color=MUTE)
    gradient_arrows(c, plot)
    return c.render()
