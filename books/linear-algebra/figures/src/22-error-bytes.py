"""Capítulo 22: error relativo y bytes del formato comprimido frente al rango k."""

from typing import Final

from figures.calc_common import dots
from figures.la_svd_model import (
    SIZE,
    compressed_bytes,
    reference_image,
    relative_error,
    svd_jacobi,
)
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

PERCENT: Final = 100.0
ORIGINAL: Final = SIZE * SIZE        # un byte por píxel
K_TICKS: Final = (0, 10, 20, 30, 40, 50, 60)
TOP: Final = Plot(90, 40, 470, 170, (0.0, float(SIZE)), (0.0, 25.0))
BOTTOM: Final = Plot(90, 290, 470, 170, (0.0, float(SIZE)), (0.0, 9000.0))


def draw() -> str:
    s = svd_jacobi(reference_image()).s
    c = Canvas(600, 520)
    TOP.frame(c, ticks(K_TICKS), ticks((0, 5, 10, 15, 20, 25)), "k",
              "error relativo de Frobenius (%)")
    dots(TOP, c, [(k, PERCENT * relative_error(s, k)) for k in range(1, SIZE + 1)], color=BLUE)
    BOTTOM.frame(c, ticks(K_TICKS), ticks((0, 2000, 4000, 6000, 8000)), "k",
                 "bytes guardados")
    BOTTOM.curve(c, [(0.0, ORIGINAL), (float(SIZE), ORIGINAL)], color=MUTE, dashed=True)
    BOTTOM.label(c, 2, ORIGINAL + 600, "la imagen original: 4096 bytes", MUTE)
    BOTTOM.curve(c, [(k, compressed_bytes(k)) for k in range(SIZE + 1)], color=YEL)
    BOTTOM.label(c, 36, compressed_bytes(36) + 1500, "rango k: 10 + 136·k bytes", YEL)
    return c.render()
