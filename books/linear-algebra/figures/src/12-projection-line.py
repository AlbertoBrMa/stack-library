"""Capítulo 12: la proyección de b = (1, 2) sobre la recta de a = (3, 1) y su error."""

from typing import Final

from figures.la_plane import Vec2, project
from figures.la_vec import FramedPlane, right_angle_mark
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

A: Final[Vec2] = (3.0, 1.0)
B: Final[Vec2] = (1.0, 2.0)
MARK: Final = 0.18


def draw() -> str:
    c = Canvas(460, 315)
    plane = FramedPlane.window(60, 262, 90, (-0.4, 4.2), (-0.4, 2.6))
    plane.axes(c)
    plane.line_through(c, (0.0, 0.0), A)
    p = project(B, A)
    error = (B[0] - p[0], B[1] - p[1])
    right_angle_mark(plane, c, p, A, error, MARK)
    plane.vector(c, A, color=BLUE, label="a = (3, 1)", offset=(-20, 16))
    plane.vector(c, B, color=INK, label="b = (1, 2)", offset=(-34, -12))
    plane.vector(c, p, color=YEL, label="p = (1,5; 0,5)", offset=(-6, 18))
    plane.segment(c, p, B, color=INK)
    middle = (p[0] + error[0] / 2, p[1] + error[1] / 2)
    plane.label(c, middle, "e = b \N{MINUS SIGN} p", offset=(8, 0))
    return c.render()
