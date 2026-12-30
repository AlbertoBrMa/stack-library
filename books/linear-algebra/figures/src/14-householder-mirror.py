"""Capítulo 14: la reflexión de Householder que lleva x = (3, 4) al eje, alfa·e₁ = (-5, 0)."""

from typing import Final

from figures.la_plane import Vec2
from figures.la_vec import FramedPlane
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

X: Final[Vec2] = (3.0, 4.0)
NORM: Final = 5.0
IMAGE: Final[Vec2] = (-NORM, 0.0)
OTHER: Final[Vec2] = (NORM, 0.0)
ALPHA_E1: Final = "\N{GREEK SMALL LETTER ALPHA}·e₁"
V_LABEL_AT: Final[Vec2] = (-6.2, 2.2)


def _mirror_direction(x: Vec2, w: Vec2) -> Vec2:
    """Dirección del espejo que lleva x a w: perpendicular a v = x - w."""
    vx, vy = x[0] - w[0], x[1] - w[1]
    return (-vy, vx)


def draw() -> str:
    c = Canvas(600, 330)
    plane = FramedPlane.window(330, 270, 46, (-6.4, 5.8), (-1.2, 5.4))
    plane.axes(c)
    plane.line_through(c, (0.0, 0.0), _mirror_direction(X, OTHER), color=MUTE, dashed=True)
    plane.line_through(c, (0.0, 0.0), _mirror_direction(X, IMAGE), color=MUTE, width=1.5)
    plane.vector(c, (X[0] - IMAGE[0], X[1] - IMAGE[1]), start=IMAGE, color=YEL)
    plane.label(c, V_LABEL_AT, f"v = x \N{MINUS SIGN} {ALPHA_E1} = (8, 4)", color=YEL)
    plane.vector(c, X, color=INK, label="x = (3, 4)", offset=(8, -6))
    plane.vector(c, IMAGE, color=BLUE, label=f"{ALPHA_E1} = (\N{MINUS SIGN}5, 0)",
                 offset=(-10, -14))
    plane.dot(c, OTHER, hollow=True)
    plane.label(c, OTHER, "(5, 0)", color=MUTE, offset=(-14, -14))
    plane.label(c, (-2.3, 4.6), "espejo", color=MUTE)
    return c.render()
