"""Capítulo 17: seis placas del AR(1) de referencia, sus bandas y el corte en el instante 100."""

from typing import Final

from figures.plot_axes import Plot, spaced, ticks
from figures.prob_plot import indexed, normal_pdf, rng, vline
from figures.prob_proc_model import AR_COEF, AR_SIGMA_W, ar1
from figures.prob_proc_plot import bands, side_histogram
from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas

BOARDS: Final = 500
SAMPLES: Final = 200
SHOWN: Final = 6
CUT: Final = 100
SPAN: Final = (-3.5, 3.5)
BINS: Final = 28
MAIN: Final = Plot(56.0, 34.0, 420.0, 260.0, (0.0, float(SAMPLES)), SPAN)
SIDE: Final = Plot(522.0, 34.0, 100.0, 260.0, (0.0, 0.6), SPAN)


def boards() -> list[list[float]]:
    """Las 500 placas del capítulo, en el mismo orden de sorteo."""
    gen = rng()
    return [ar1(SAMPLES, AR_COEF, AR_SIGMA_W, gen) for _ in range(BOARDS)]


def draw() -> str:
    c = Canvas(640, 350)
    data = boards()
    bands(c, MAIN, 1.0, 2.0)
    MAIN.frame(c, ticks(range(0, SAMPLES + 1, 50)), ticks([-3, -2, -1, 0, 1, 2, 3]),
               "muestra n", "tensión (mV)")
    for board in data[1:SHOWN]:
        MAIN.curve(c, indexed(board), color=MUTE, width=THIN)
    MAIN.curve(c, indexed(data[0]), color=BLUE)
    vline(MAIN, c, CUT, color=INK, dashed=True)
    MAIN.note(c, CUT + 3, SPAN[1] - 0.3, f"corte en n = {CUT}", color=INK)
    SIDE.frame(c, ticks([0, 0.4], 1), [], "densidad", "")
    side_histogram(SIDE, c, [board[CUT] for board in data], BINS)
    SIDE.curve(c, [(normal_pdf(y), y) for y in spaced(*SPAN, 140)], color=INK)
    return c.render()
