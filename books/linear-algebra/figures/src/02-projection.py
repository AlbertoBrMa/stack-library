"""Capítulo 2: la proyección de u sobre v y el resto perpendicular."""

from typing import Final

from figures.la_plane import Vec2, project
from figures.la_vec import FramedPlane, angle_arc, right_angle_mark
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 420.0
HEIGHT: Final = 290.0
SCALE: Final = 66.0
ORIGIN: Final = (50.0, 245.0)
U: Final[Vec2] = (2.0, 3.0)
V: Final[Vec2] = (4.0, 1.0)
ARC_RADIUS: Final = 0.7
MARK: Final = 0.2


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    plane = FramedPlane.window(ORIGIN[0], ORIGIN[1], SCALE, (-0.5, 5.2), (-0.5, 3.4))
    plane.axes(c)
    p = project(U, V)
    plane.line_through(c, (0.0, 0.0), V, color=BLUE, dashed=True)
    plane.vector(c, V, color=BLUE, label="v = (4, 1)", offset=(-10, 18))
    plane.vector(c, p, color=YEL)
    plane.label(c, p, "proyección", color=YEL, offset=(-18, 18))
    plane.segment(c, U, p, color=MUTE)
    right_angle_mark(plane, c, p, (-V[0], -V[1]), (U[0] - p[0], U[1] - p[1]), MARK)
    plane.label(c, ((U[0] + p[0]) / 2, (U[1] + p[1]) / 2), "r = u \N{MINUS SIGN} proyección",
                color=MUTE, offset=(10, 0))
    plane.vector(c, U, color=INK, label="u = (2, 3)", offset=(-30, -10))
    mid = angle_arc(plane, c, V, U, ARC_RADIUS)
    plane.label(c, mid, "\N{GREEK SMALL LETTER THETA}", color=MUTE, offset=(4, -4))
    return c.render()
