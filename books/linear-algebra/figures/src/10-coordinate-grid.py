"""Capítulo 10: la rejilla de las combinaciones de b₁ = (2, 1) y b₂ = (-1, 1), y v = 2·b₁ + b₂."""

from typing import Final

from figures.la_plane import Matrix2, Vec2, VectorPlane
from figures.la_space import chain
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

B1: Final[Vec2] = (2.0, 1.0)
B2: Final[Vec2] = (-1.0, 1.0)
COORDS: Final = (2, 1)
BASIS: Final[Matrix2] = ((B1[0], B2[0]), (B1[1], B2[1]))
REACH: Final = 9


def draw() -> str:
    c = Canvas(440, 440)
    plane = VectorPlane(220, 220, 44, 4.5)
    plane.grid_image(c, BASIS, reach=REACH)
    plane.axes(c)
    steps = [B1] * COORDS[0] + [B2] * COORDS[1]
    tip = chain(plane, c, steps, color=INK)
    plane.vector(c, B1, color=BLUE, label="b₁", offset=(4, 12))
    plane.vector(c, B2, color=YEL, label="b₂", offset=(-22, -8))
    plane.dot(c, tip)
    plane.label(c, tip, "v = (3, 3) = 2·b₁ + b₂", offset=(-8, -16), anchor="end")
    return c.render()
