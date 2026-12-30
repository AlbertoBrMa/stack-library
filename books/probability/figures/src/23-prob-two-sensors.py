"""Capítulo 23: el error de combinar el NTC y el termopar en función del peso del NTC."""

from typing import Final

from figures.calc_common import dot
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.prob_est_wiener_model import COUPLE_SIGMA, NTC_SIGMA, best_weight, combined_rms
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 560, 280, (0.0, 1.0), (0.0, 0.55))
HALF: Final = 0.5


def draw() -> str:
    c = Canvas(660, 380)
    AX.frame(c, ticks((0, 0.2, 0.4, 0.6, 0.8, 1), digits=1),
             ticks((0, 0.1, 0.2, 0.3, 0.4, 0.5), digits=1), "peso w del NTC",
             "error eficaz (K)")
    for level, name in ((COUPLE_SIGMA, "solo el termopar"), (NTC_SIGMA, "solo el NTC")):
        c.line([AX.px(0.0, level), AX.px(1.0, level)], color=MUTE, width=THIN, dashed=True)
        AX.label(c, 0.75 if level < NTC_SIGMA else 0.05, level - 0.025, name, color=MUTE)
    AX.curve(c, [(w, combined_rms(w)) for w in spaced(0.0, 1.0, 200)], color=BLUE)
    w_best = best_weight()
    dot(AX, c, w_best, combined_rms(w_best), color=BLUE)
    AX.label(c, w_best + 0.01, combined_rms(w_best) - 0.035,
             f"óptimo: w = {decimal(w_best, 3)}, {decimal(combined_rms(w_best), 3)} K", color=BLUE)
    dot(AX, c, HALF, combined_rms(HALF), color=YEL)
    AX.label(c, HALF + 0.01, combined_rms(HALF) - 0.03,
             f"media simple: {decimal(combined_rms(HALF), 3)} K", color=YEL)
    return c.render()
