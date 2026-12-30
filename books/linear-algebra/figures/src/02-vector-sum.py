"""Capítulo 2: la suma de dos vectores por la regla del paralelogramo y su resta."""

from typing import Final

from figures.la_plane import Vec2
from figures.la_vec import FramedPlane
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 420.0
HEIGHT: Final = 290.0
SCALE: Final = 62.0
ORIGIN: Final = (60.0, 240.0)
U: Final[Vec2] = (3.0, 1.0)
V: Final[Vec2] = (1.0, 2.0)


def add(a: Vec2, b: Vec2) -> Vec2:
    return (a[0] + b[0], a[1] + b[1])


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    plane = FramedPlane.window(ORIGIN[0], ORIGIN[1], SCALE, (-0.5, 5.0), (-0.5, 3.6))
    plane.axes(c)
    total = add(U, V)
    plane.segment(c, U, total, color=YEL)
    plane.segment(c, V, total, color=BLUE)
    plane.vector(c, (V[0] - U[0], V[1] - U[1]), start=U, color=MUTE)
    plane.label(c, (2.0, 1.5), "v \N{MINUS SIGN} u", color=MUTE, offset=(10, 26))
    plane.vector(c, U, color=BLUE, label="u = (3, 1)", offset=(-4, 16))
    plane.vector(c, V, color=YEL, label="v = (1, 2)", offset=(-34, -14))
    plane.vector(c, total, color=INK, label="u + v = (4, 3)", offset=(6, -6))
    return c.render()
