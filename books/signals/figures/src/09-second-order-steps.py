"""Capítulo 9: escalón de un segundo orden con ωn = 1 rad/s y cinco amortiguamientos."""

from collections.abc import Callable

from figures.plot_axes import Plot, decimal, ticks
from figures.sig_laplace import second_order_step
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

ZETA = "\N{GREEK SMALL LETTER ZETA}"
CURVES = (
    (0.1, MUTE, (5.2, 1.62)),
    (0.3, YEL, (2.0, 1.45)),
    (0.5, BLUE, (4.6, 1.2)),
    (0.707, INK, (7.0, 1.08)),
    (1.0, INK, (2.6, 0.55)),
)


def response(zeta: float) -> Callable[[float], float]:
    return lambda t: second_order_step(zeta, 1.0, t)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 520, 260, (0, 15), (0, 1.8))
    ax.frame(c, ticks(range(0, 16, 3), unit="s"), ticks([0, 0.5, 1, 1.5], 1), "tiempo", "salida")
    for zeta, color, (lx, ly) in CURVES:
        dashed = zeta == 1.0
        ax.function(c, response(zeta), color=color, dashed=dashed)
        ax.label(c, lx, ly, f"{ZETA} = {decimal(zeta)}", color)
    return c.render()
