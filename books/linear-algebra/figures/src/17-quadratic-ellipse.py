"""Capítulo 17: las curvas de nivel q = 1 y q = 4 de q(x) = xᵀSx con S = [[5, 2], [2, 2]]."""

import math
from typing import Final

from figures.la_eig_model import QUADRATIC_PAIRS
from figures.la_plane import Matrix2, VectorPlane
from figures.linalg import unit
from figures.style import BLUE, YEL
from figures.svg import Canvas

SIZE: Final = 460.0
PLANE: Final = VectorPlane(230.0, 230.0, 100.0, 2.1)
LEVELS: Final = (1.0, 4.0)
DIGITS: Final = 6           # redondeo de lo que sale de la raíz, para no depender del último bit
LABELS: Final = {6.0: ("q₁ (λ = 6)", (12.0, -16.0)), 1.0: ("q₂ (λ = 1)", (8.0, 6.0))}


def _semi_axes() -> list[tuple[float, tuple[float, float]]]:
    """(λ, semieje de q = 1): el autovector unitario dividido por √λ."""
    axes = []
    for lam, v in QUADRATIC_PAIRS:
        u = unit(v)
        axes.append((lam, (round(u[0] / math.sqrt(lam), DIGITS), round(u[1] / math.sqrt(lam),
                                                                          DIGITS))))
    return axes


def draw() -> str:
    c = Canvas(SIZE, SIZE)
    PLANE.axes(c, 1.0)
    axes = _semi_axes()
    for _, v in QUADRATIC_PAIRS:
        PLANE.line_through(c, (0.0, 0.0), v, dashed=True)
    (_, p), (_, q) = axes
    unit_ellipse: Matrix2 = ((p[0], q[0]), (p[1], q[1]))
    for level in LEVELS:
        PLANE.circle_image(c, unit_ellipse, radius=math.sqrt(level), color=BLUE)
    for (lam, semi), color in zip(axes, (YEL, BLUE), strict=True):
        text, offset = LABELS[lam]
        PLANE.vector(c, semi, color=color, label=text, offset=offset)
    return c.render()
