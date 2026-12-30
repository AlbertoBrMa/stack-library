"""Capítulo 15: la rejilla transformada por A = [[3, 2], [1, 4]] y sus dos rectas invariantes."""

from typing import Final

from figures.la_eig_model import REFERENCE, REFERENCE_PAIRS
from figures.la_matrix import pair_text
from figures.la_plane import VectorPlane, apply
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

SIZE: Final = 420.0
PLANE: Final = VectorPlane(210.0, 210.0, 32.0, 6.0)
TICK_STEP: Final = 2.0
E1: Final = (1.0, 0.0)
LABEL_OFFSETS: Final = ((-48.0, -4.0), (-6.0, 16.0))


def draw() -> str:
    c = Canvas(SIZE, SIZE)
    PLANE.grid_image(c, REFERENCE)
    PLANE.axes(c, TICK_STEP)
    for _, v in REFERENCE_PAIRS:
        PLANE.line_through(c, (0.0, 0.0), v, color=BLUE, dashed=True)
    for (_, v), offset in zip(REFERENCE_PAIRS, LABEL_OFFSETS, strict=True):
        image = apply(REFERENCE, v)
        PLANE.vector(c, image, color=BLUE, label="A·" + pair_text(v))
        PLANE.vector(c, v, color=INK, label=pair_text(v), offset=offset)
    PLANE.vector(c, apply(REFERENCE, E1), color=YEL, label="A·e₁")
    PLANE.vector(c, E1, color=YEL, label="e₁", offset=(2.0, 12.0))
    return c.render()
