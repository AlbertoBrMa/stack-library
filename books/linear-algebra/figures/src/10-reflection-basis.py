"""Capítulo 10: la reflexión respecto de y = x/2, en la base canónica y en la base b₁, b₂."""

from typing import Final

from figures.calc_func import AxisNames
from figures.la_matrix import pair_text
from figures.la_plane import IDENTITY, Matrix2, Vec2, VectorPlane, apply
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

B1: Final[Vec2] = (2.0, 1.0)
B2: Final[Vec2] = (-1.0, 2.0)
REFLECTION: Final[Matrix2] = ((0.6, 0.8), (0.8, -0.6))
POINT: Final[Vec2] = (1.0, 3.0)
DIAGONAL: Final[Matrix2] = ((1.0, 0.0), (0.0, -1.0))
POINT_IN_BASIS: Final[Vec2] = (1.0, 1.0)
SCALE: Final = 34
EXTENT: Final = 3.6
TOP_Y: Final = 165
BOTTOM_Y: Final = 475
CX: Final = 200


def _panel(c: Canvas, plane: VectorPlane, vectors: tuple[Vec2, Vec2], point: Vec2,
           reflect: Matrix2) -> None:
    plane.grid_image(c, IDENTITY)
    plane.line_through(c, (0.0, 0.0), vectors[0], color=INK)
    plane.vector(c, vectors[0], color=BLUE, label="b₁", offset=(4, 12))
    plane.vector(c, vectors[1], color=YEL, label="b₂", offset=(-22, -6))
    image = apply(reflect, point)
    plane.segment(c, point, image)
    plane.dot(c, point)
    plane.dot(c, image, hollow=True)
    plane.label(c, point, pair_text(point, 0), offset=(8, -8))
    plane.label(c, image, pair_text(image, 0), offset=(8, 10))


def draw() -> str:
    c = Canvas(400, 615)
    top = VectorPlane(CX, TOP_Y, SCALE, EXTENT)
    top.axes(c, tick_step=None)
    _panel(c, top, (B1, B2), POINT, REFLECTION)
    c.text(CX, 16, "base canónica: A = (1/5)·[[3, 4], [4, \N{MINUS SIGN}3]]")
    bottom = VectorPlane(CX, BOTTOM_Y, SCALE, EXTENT)
    bottom.axes(c, tick_step=None, names=AxisNames("c₁", "c₂"))
    _panel(c, bottom, ((1.0, 0.0), (0.0, 1.0)), POINT_IN_BASIS, DIAGONAL)
    c.text(CX, 326, "base b₁, b₂: D = [[1, 0], [0, \N{MINUS SIGN}1]]")
    return c.render()
