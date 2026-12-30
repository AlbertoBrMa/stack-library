"""Capítulo 16: respuesta al impulso del resonador y[k] = 1,6·y[k-1] - 0,89·y[k-2] + x[k]."""

from typing import Final

from figures.la_eig_iir_model import iir_envelope, iir_impulse
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, THIN
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 300.0
SAMPLES: Final = 61
PLOT: Final = Plot(60.0, 24.0, 470.0, 220.0, (-1.0, SAMPLES), (-2.0, 2.0))
STEM_DOT: Final = 2.5


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, SAMPLES, 10)), ticks((-2, -1, 0, 1, 2)), "muestra k", "y[k]")
    zero = PLOT.y(0.0)
    c.line([(PLOT.left, zero), (PLOT.right, zero)], color=MUTE, width=THIN)
    envelope = iir_envelope(SAMPLES)
    for sign in (1.0, -1.0):
        PLOT.curve(c, [(k, sign * e) for k, e in enumerate(envelope)], color=MUTE, dashed=True)
    for k, y in enumerate(iir_impulse(SAMPLES)):
        c.line([PLOT.px(k, 0.0), PLOT.px(k, y)], color=BLUE)
        c.circle(*PLOT.px(k, y), STEM_DOT, fill=BLUE)
    return c.render()
