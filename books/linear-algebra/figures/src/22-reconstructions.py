"""Capítulo 22: la imagen de referencia y sus aproximaciones de rango 1, 5, 10, 20 y 40."""

from typing import Final

from figures.la_matrix import entry
from figures.la_svd_image import draw_pixels
from figures.la_svd_model import (
    SIZE,
    rank_k,
    reference_image,
    relative_error,
    svd_jacobi,
    to_pixels,
)
from figures.svg import Canvas

RANKS: Final = (1, 5, 10, 20, 40)
PIXEL: Final = 2.5
COLUMNS: Final = 3
CELL_W: Final = 190.0
CELL_H: Final = 200.0
MARGIN: Final = 15.0
PERCENT: Final = 100


def draw() -> str:
    image = reference_image()
    svd = svd_jacobi(image)
    panels = [(image, "original (k = 64)")]
    for k in RANKS:
        error = round(PERCENT * relative_error(svd.s, k), 1)
        caption = f"k = {k}: error {entry(error)} %"
        panels.append((to_pixels(rank_k(svd, k)), caption))
    c = Canvas(COLUMNS * CELL_W, 2 * CELL_H)
    side = SIZE * PIXEL
    for n, (pixels, caption) in enumerate(panels):
        x = (n % COLUMNS) * CELL_W + (CELL_W - side) / 2
        y = (n // COLUMNS) * CELL_H + MARGIN
        draw_pixels(c, x, y, pixels, pixel=PIXEL, caption=caption)
    return c.render()
