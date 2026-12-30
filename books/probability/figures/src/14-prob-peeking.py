"""Capítulo 14: falsos positivos de un test A/A parando en la primera mirada con p < 0,05."""

from typing import Final

from figures.calc_common import dots
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_stat_test_model import ALPHA, BATCH, LOOKS, peeking_rates
from figures.style import BLUE, MUTE, THIN
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 240, (0.0, LOOKS + 1.0), (0.0, 0.3))


def draw() -> str:
    c = Canvas(640, 330)
    AX.frame(c, ticks((1, 5, 10, 15, 20)), ticks((0, 0.1, 0.2, 0.3), digits=1),
             f"número de miradas (una cada {BATCH} visitas por versión)", "falsos positivos")
    c.line([AX.px(0.0, ALPHA), AX.px(LOOKS + 1.0, ALPHA)], color=MUTE, width=THIN, dashed=True)
    dots(AX, c, list(enumerate(peeking_rates(), start=1)), color=BLUE)
    AX.note(c, 14.0, ALPHA + 0.012, f"una sola mirada: {decimal(ALPHA)}", color=MUTE)
    return c.render()
