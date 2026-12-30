"""Capítulo 20: los 64 valores singulares de la imagen de referencia, en escala logarítmica."""

from typing import Final

from figures.calc_common import dots
from figures.la_logplot import decade_ticks, exponent, log_points
from figures.la_svd_model import SIZE, reference_image, relative_error, svd_jacobi
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

MARKED: Final = (5, 20)
TOP_EXPONENT: Final = 4
PERCENT: Final = 100


def draw() -> str:
    s = svd_jacobi(reference_image()).s
    c = Canvas(620, 330)
    ax = Plot(80, 30, 500, 230, (0.0, SIZE + 1.0), (0.0, float(TOP_EXPONENT)))
    ax.frame(c, ticks((1, 10, 20, 30, 40, 50, 64)), decade_ticks(range(TOP_EXPONENT + 1)),
             "k", "σₖ (escala logarítmica)")
    for k in MARKED:
        ax.curve(c, [(k, 0.0), (k, float(TOP_EXPONENT))], color=MUTE, dashed=True)
        error = round(PERCENT * relative_error(s, k))
        ax.label(c, k, exponent(s[k - 1]) + 0.35, f"k = {k}: error {error} %", MUTE)
    dots(ax, c, log_points((k + 1, sigma) for k, sigma in enumerate(s)), color=BLUE)
    return c.render()
