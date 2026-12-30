"""Capítulo 14: los p-valores de las ideas sin efecto (uniformes) y con efecto (cerca de cero)."""

from typing import Final

from figures.calc_labels import grouped
from figures.plot_axes import Plot, ticks
from figures.prob_plot import density_histogram, vline
from figures.prob_stat_test_model import ALPHA, idea_p_values
from figures.style import ACCENT, MUTE, STROKE, WARM
from figures.svg import Canvas

LEFT: Final = 70
WIDTH: Final = 540
HEIGHT: Final = 120
GAP: Final = 175
BINS: Final = 20
Y_TOP: Final = 10.0


def _panel(c: Canvas, top: float, values: list[float], title: str, *, last: bool) -> None:
    ax = Plot(LEFT, top, WIDTH, HEIGHT, (0.0, 1.0), (0.0, Y_TOP))
    ax.frame(c, ticks((0, 0.2, 0.4, 0.6, 0.8, 1.0), digits=1), ticks((0, 5, 10)),
             "p-valor" if last else "", "densidad")
    density_histogram(ax, c, values, BINS, tone=WARM if last else ACCENT)
    vline(ax, c, ALPHA, color=MUTE, dashed=True, width=STROKE)
    ax.label(c, 0.3, Y_TOP * 0.8, title)


def draw() -> str:
    c = Canvas(640, 370)
    null, real = idea_p_values()
    _panel(c, 30, null, f"{grouped(len(null))} experimentos sin efecto", last=False)
    sigma = "\N{GREEK SMALL LETTER SIGMA}"
    _panel(c, 30 + GAP, real, f"{grouped(len(real))} con efecto de medio {sigma}", last=True)
    return c.render()
