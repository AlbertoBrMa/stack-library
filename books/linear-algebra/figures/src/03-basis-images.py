"""Capítulo 3: las columnas de A son las imágenes de e1 y e2."""

from typing import Final

from figures.la_matrix import column_marks, matrix
from figures.la_plane import Matrix2, VectorPlane, apply
from figures.style import ACCENT, BLUE, MUTE, WARM, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 520.0
HEIGHT: Final = 320.0
PLANE: Final = VectorPlane(165.0, 160.0, 45.0, 3.0)
A: Final[Matrix2] = ((2.0, -1.0), (1.0, 1.0))
MATRIX_X: Final = 400.0
MATRIX_Y: Final = 134.0
ENTRIES: Final = (("2", "\N{MINUS SIGN}1"), ("1", "1"))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLANE.grid_image(c, color=MUTE)
    PLANE.grid_image(c, A, color=BLUE)
    PLANE.square_image(c, A)
    PLANE.axes(c, tick_step=None)
    PLANE.vector(c, apply(A, (1.0, 0.0)), color=BLUE, label="A·e\N{SUBSCRIPT ONE} = (2, 1)",
                 offset=(4, 14))
    PLANE.vector(c, apply(A, (0.0, 1.0)), color=YEL)
    PLANE.label(c, apply(A, (0.0, 1.0)), "A·e\N{SUBSCRIPT TWO} = (\N{MINUS SIGN}1, 1)",
                color=YEL, anchor="end", offset=(-4, -10))
    marks = column_marks(0, 2, ACCENT) | column_marks(1, 2, WARM)
    c.text(MATRIX_X - 14, MATRIX_Y + 26, "A =", TextStyle(anchor="end"))
    matrix(c, MATRIX_X, MATRIX_Y, ENTRIES, marks=marks)
    return c.render()
