"""Capítulo 22: las cuatro primeras piezas de rango 1, σᵢ·uᵢ·vᵢᵀ, de la imagen de referencia."""

from typing import Final

from figures.la_svd_image import draw_pixels
from figures.la_svd_model import SIZE, reference_image, svd_jacobi
from figures.svg import Canvas

PIECES: Final = 4
PIXEL: Final = 2.0
CELL_W: Final = 150.0
MID_GRAY: Final = 128.0     # las piezas 2 a 4 tienen signo: el cero se pinta gris medio
SUBSCRIPTS: Final = "₁₂₃₄"


def draw() -> str:
    svd = svd_jacobi(reference_image())
    c = Canvas(PIECES * CELL_W, SIZE * PIXEL + 50)
    side = SIZE * PIXEL
    for t in range(PIECES):
        u, s, v = svd.u[t], svd.s[t], svd.v[t]
        offset = 0.0 if t == 0 else MID_GRAY
        pixels = [[offset + s * ui * vj for vj in v] for ui in u]
        i = SUBSCRIPTS[t]
        draw_pixels(c, t * CELL_W + (CELL_W - side) / 2, 10, pixels, pixel=PIXEL,
                    caption=f"\N{GREEK SMALL LETTER SIGMA}{i}·u{i}·v{i}ᵀ")
    return c.render()
