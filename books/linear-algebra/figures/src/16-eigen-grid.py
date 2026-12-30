"""Capítulo 16: en la base de autovectores, A = [[3, 2], [1, 4]] solo estira (por 5 y por 2)."""

from typing import Final

from figures.la_eig_model import EIGEN_BASIS, REFERENCE, REFERENCE_PAIRS
from figures.la_matrix import entry
from figures.la_plane import VectorPlane, compose
from figures.style import BLUE, INK, YEL, YEL_BG
from figures.svg import Canvas

SIZE: Final = 440.0
PLANE: Final = VectorPlane(220.0, 220.0, 21.0, 9.5)
TICK_STEP: Final = 3.0
GRID_REACH: Final = 5
NAME_OFFSETS: Final = ((-30.0, -8.0), (-8.0, 16.0))


def draw() -> str:
    c = Canvas(SIZE, SIZE)
    PLANE.grid_image(c, EIGEN_BASIS, reach=GRID_REACH)
    PLANE.axes(c, TICK_STEP)
    PLANE.square_image(c, compose(REFERENCE, EIGEN_BASIS), fill=YEL_BG, stroke=YEL)
    PLANE.square_image(c, EIGEN_BASIS)
    for k, ((lam, v), offset) in enumerate(zip(REFERENCE_PAIRS, NAME_OFFSETS, strict=True)):
        image = (lam * v[0], lam * v[1])
        PLANE.vector(c, image, color=BLUE, label=f"{entry(lam)}·v{'₁₂'[k]}")
        PLANE.vector(c, v, color=INK, label=f"v{'₁₂'[k]}", offset=offset)
    return c.render()
