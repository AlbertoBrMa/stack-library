"""Capítulo 3: seis transformaciones lineales del plano aplicadas a la rejilla y a una F."""

import math
from typing import Final

from figures.la_plane import Matrix2, VectorPlane
from figures.la_vec import shape_image, shape_outline
from figures.style import BLUE, INK
from figures.svg import Canvas, TextStyle

WIDTH: Final = 660.0
HEIGHT: Final = 486.0
COLUMNS: Final = 3
CELL_W: Final = 210.0
CELL_H: Final = 240.0
SCALE: Final = 44.0
EXTENT: Final = 2.0
TITLE_GAP: Final = 30.0
TOP: Final = 12.0
LEFT: Final = 6.0
ANGLE: Final = math.radians(30)
COS, SIN = round(math.cos(ANGLE), 9), round(math.sin(ANGLE), 9)
PROJ_DIR: Final = (2.0, 1.0)
NORM2: Final = PROJ_DIR[0] ** 2 + PROJ_DIR[1] ** 2
PANELS: Final[tuple[tuple[str, Matrix2], ...]] = (
    ("giro de 30°", ((COS, -SIN), (SIN, COS))),
    ("escalado (1,5; 0,5)", ((1.5, 0.0), (0.0, 0.5))),
    ("cizalla, k = 1", ((1.0, 1.0), (0.0, 1.0))),
    ("reflexión en el eje x", ((1.0, 0.0), (0.0, -1.0))),
    ("reflexión en y = x", ((0.0, 1.0), (1.0, 0.0))),
    ("proyección sobre (2, 1)", (
        (PROJ_DIR[0] * PROJ_DIR[0] / NORM2, PROJ_DIR[0] * PROJ_DIR[1] / NORM2),
        (PROJ_DIR[1] * PROJ_DIR[0] / NORM2, PROJ_DIR[1] * PROJ_DIR[1] / NORM2),
    )),
)


def panel(c: Canvas, index: int, title: str, a: Matrix2) -> None:
    col, row = index % COLUMNS, index // COLUMNS
    cx = LEFT + CELL_W * (col + 0.5)
    top = TOP + row * CELL_H
    plane = VectorPlane(cx, top + TITLE_GAP + EXTENT * SCALE + 8, SCALE, EXTENT)
    plane.grid_image(c, a, color=BLUE)
    plane.axes(c, tick_step=None)
    shape_outline(plane, c)
    shape_image(plane, c, a)
    c.text(cx, top, title, TextStyle(color=INK))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    for index, (title, a) in enumerate(PANELS):
        panel(c, index, title, a)
    return c.render()


