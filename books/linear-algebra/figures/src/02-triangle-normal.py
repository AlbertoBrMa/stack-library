"""Capítulo 2: la normal de un triángulo como producto vectorial de dos aristas."""

from typing import Final

from figures.em_vectors import Oblique, Vec3, arrow3, axes3, label3
from figures.linalg import norm
from figures.style import BLUE, BLUE_BG, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 460.0
HEIGHT: Final = 360.0
PROJ: Final = Oblique((210.0, 262.0), 62.0)
AXIS_LENGTH: Final = 3.6
A: Final[Vec3] = (0.0, 0.0, 0.0)
B: Final[Vec3] = (2.0, 0.0, 1.5)
C: Final[Vec3] = (0.0, 3.0, 0.0)
NORMAL_DRAWN: Final = 1.8       # longitud dibujada de la normal (la real mide 7,5)
LIGHT_FROM: Final[Vec3] = (0.0, 2.6, 3.4)
LIGHT_TO: Final[Vec3] = (0.0, 2.6, 2.2)


def sub(p: Vec3, q: Vec3) -> Vec3:
    return (p[0] - q[0], p[1] - q[1], p[2] - q[2])


def cross(u: Vec3, v: Vec3) -> Vec3:
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    axes3(c, PROJ, AXIS_LENGTH)
    c.polygon([PROJ.px(p) for p in (A, B, C)], fill=BLUE_BG, stroke=BLUE, opacity=0.8)
    arrow3(c, PROJ, A, B, color=BLUE)
    arrow3(c, PROJ, A, C, color=BLUE)
    label3(c, PROJ, B, "B", offset=(-12, 6), color=BLUE)
    label3(c, PROJ, C, "C", offset=(4, 14), color=BLUE)
    label3(c, PROJ, A, "A", offset=(10, 12), color=BLUE)
    n = cross(sub(B, A), sub(C, A))
    length = norm(n)
    centre = tuple(sum(p[k] for p in (A, B, C)) / 3 for k in range(3))
    g: Vec3 = (centre[0], centre[1], centre[2])
    tip: Vec3 = (g[0] + NORMAL_DRAWN * n[0] / length, g[1], g[2] + NORMAL_DRAWN * n[2] / length)
    arrow3(c, PROJ, g, tip, color=YEL, width=2.0)
    label3(c, PROJ, tip, "n = (B \N{MINUS SIGN} A) \N{MULTIPLICATION SIGN} (C \N{MINUS SIGN} A)",
           offset=(0, -14), color=YEL)
    arrow3(c, PROJ, LIGHT_FROM, LIGHT_TO, color=MUTE)
    label3(c, PROJ, LIGHT_FROM, "luz", offset=(0, -12), color=MUTE)
    return c.render()
