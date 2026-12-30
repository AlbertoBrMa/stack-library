"""Capítulo 5: densidad y distribución del tiempo entre peticiones (exponencial, 80 por segundo)."""

import math
from typing import Final

from figures.calc_common import dot, shade_under
from figures.calc_labels import SUPERSCRIPTS
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_est_queue_model import LAMBDA
from figures.prob_plot import vline
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 560.0
RATE: Final = LAMBDA        # peticiones por segundo
T_MAX: Final = 60.0         # ms
CUT: Final = 25.0           # ms
MS: Final = 1000.0
SHADE: Final = 0.3
TOP: Final = Plot(60.0, 30.0, 510.0, 200.0, (0.0, T_MAX), (0.0, 90.0))
BOTTOM: Final = Plot(60.0, 320.0, 510.0, 190.0, (0.0, T_MAX), (0.0, 1.0))
X_TICKS: Final = ticks(range(0, 61, 10))


def pdf(t_ms: float) -> float:
    return steady(RATE * math.exp(-RATE * t_ms / MS))


def cdf(t_ms: float) -> float:
    return steady(1 - math.exp(-RATE * t_ms / MS))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    TOP.frame(c, X_TICKS, ticks(range(0, 91, 20)), "tiempo hasta la siguiente petición (ms)",
              "f(t) (por segundo)")
    shade_under(TOP, c, pdf, (CUT, T_MAX), fill=BLUE, opacity=SHADE)
    TOP.function(c, pdf, color=BLUE)
    mean = MS / RATE
    vline(TOP, c, mean, color=MUTE, dashed=True)
    TOP.label(c, mean + 0.5, 70.0, f"media: {decimal(mean)} ms", color=MUTE)
    tail = 1 - cdf(CUT)
    power = f"-{decimal(RATE * CUT / MS)}".translate(SUPERSCRIPTS)
    tail_text = (f"P(T > {decimal(CUT)} ms) = e{power} \N{ALMOST EQUAL TO} "
                 f"{decimal(round(tail, 3))}")
    TOP.label(c, CUT + 3, 25.0, tail_text, color=BLUE)
    BOTTOM.frame(c, X_TICKS, ticks((0.0, 0.25, 0.5, 0.75, 1.0), 2),
                 "tiempo hasta la siguiente petición (ms)", "F(t)")
    BOTTOM.function(c, cdf, color=INK)
    BOTTOM.curve(c, [(CUT, cdf(CUT)), (CUT, 1.0)], color=BLUE, width=2.5)
    dot(BOTTOM, c, CUT, cdf(CUT), color=BLUE)
    at_cut = f"F({decimal(CUT)} ms) = {decimal(round(cdf(CUT), 3))}"
    BOTTOM.label(c, CUT + 1, cdf(CUT) - 0.12, at_cut, color=BLUE)
    return c.render()
