"""Capítulo 1: el sistema 2x - y = 1, x + y = 5 por filas y por columnas."""

from typing import Final

from figures.la_plane import Vec2
from figures.la_vec import FramedPlane, Span
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 620.0
HEIGHT: Final = 320.0
SCALE: Final = 36.0
WINDOW: Final[Span] = (-1.5, 5.5)
ORIGIN_Y: Final = 260.0
LEFT_X: Final = 75.0
RIGHT_X: Final = 380.0
TITLE_Y: Final = 18.0
COLUMN_1: Final[Vec2] = (2.0, 1.0)
COLUMN_2: Final[Vec2] = (-1.0, 1.0)
X_SOL: Final = 2.0
Y_SOL: Final = 3.0
BOLD: Final = 2.0


def scaled(k: float, v: Vec2) -> Vec2:
    return (k * v[0], k * v[1])


def plane_at(cx: float) -> FramedPlane:
    return FramedPlane.window(cx, ORIGIN_Y, SCALE, WINDOW, WINDOW)


def rows_panel(c: Canvas) -> None:
    plane = plane_at(LEFT_X)
    plane.axes(c)
    plane.line_through(c, (0.0, -1.0), (1.0, 1.0), color=BLUE, width=BOLD)
    plane.line_through(c, (0.0, 5.0), (5.0, 0.0), color=YEL, width=BOLD)
    plane.label(c, (3.1, 5.2), "2x \N{MINUS SIGN} y = 1", color=BLUE, offset=(6, 0))
    plane.label(c, (4.0, 1.0), "x + y = 5", color=YEL, offset=(8, -8))
    plane.dot(c, (X_SOL, Y_SOL), color=BLUE)
    plane.label(c, (X_SOL, Y_SOL), "(2, 3)", offset=(10, 6))
    c.text(LEFT_X + 2 * SCALE, TITLE_Y, "por filas: dos rectas", TextStyle())


def columns_panel(c: Canvas) -> None:
    plane = plane_at(RIGHT_X)
    plane.axes(c)
    two_a1 = scaled(X_SOL, COLUMN_1)
    target = (two_a1[0] + Y_SOL * COLUMN_2[0], two_a1[1] + Y_SOL * COLUMN_2[1])
    plane.vector(c, two_a1, color=BLUE, label="2·a\N{SUBSCRIPT ONE}", offset=(-4, 16))
    plane.vector(c, scaled(Y_SOL, COLUMN_2), start=two_a1, color=YEL)
    plane.label(c, (2.5, 3.5), "3·a\N{SUBSCRIPT TWO}", color=YEL, offset=(10, 4))
    plane.vector(c, target, color=INK, label="b = (1, 5)", offset=(8, 0))
    plane.vector(c, COLUMN_2, color=YEL, label="a\N{SUBSCRIPT TWO}", offset=(-20, -4))
    plane.label(c, (1.0, 0.5), "a\N{SUBSCRIPT ONE}", color=BLUE, offset=(-2, -14))
    plane.dot(c, COLUMN_1, color=BLUE)
    c.text(RIGHT_X + 2 * SCALE, TITLE_Y,
           "por columnas: 2·a\N{SUBSCRIPT ONE} + 3·a\N{SUBSCRIPT TWO} = b", TextStyle())


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    rows_panel(c)
    columns_panel(c)
    return c.render()
