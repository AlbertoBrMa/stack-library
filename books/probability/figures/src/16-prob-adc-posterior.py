"""Capítulo 16: muestras de la posteriori (mu, sigma) del ADC, una de cada diez de la cadena."""

from typing import Final

from figures.calc_common import dot
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import scatter
from figures.prob_stat_bayes_model import BURN_IN, GOOD_STEP, metropolis
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

AX: Final = Plot(80, 30, 520, 290, (512.22, 512.40), (0.16, 0.40))
THIN: Final = 10
MLE: Final = (512.312, 0.289)          # capítulo 12
TRUE: Final = (512.3, 0.3)
CROSS: Final = 7.0


def _cross(c: Canvas, x: float, y: float) -> None:
    px, py = AX.px(x, y)
    c.line([(px - CROSS, py), (px + CROSS, py)], color=YEL, width=2.0)
    c.line([(px, py - CROSS), (px, py + CROSS)], color=YEL, width=2.0)


def draw() -> str:
    c = Canvas(640, 380)
    mu = "\N{GREEK SMALL LETTER MU}"
    sigma = "\N{GREEK SMALL LETTER SIGMA}"
    AX.frame(c, ticks((512.24, 512.28, 512.32, 512.36, 512.40), digits=2),
             ticks((0.16, 0.2, 0.24, 0.28, 0.32, 0.36, 0.4), digits=2),
             f"{mu} (LSB)", f"{sigma} (LSB)")
    samples = metropolis(GOOD_STEP)[BURN_IN::THIN]
    scatter(c, AX, samples, color=BLUE, radius=1.6)
    _cross(c, *MLE)
    dot(AX, c, *TRUE, color=YEL, hollow=True, r=5.0)
    AX.label(c, 512.318, 0.39, "+ máxima verosimilitud (cap. 12)", color=YEL)
    AX.label(c, 512.318, 0.37, "\N{WHITE CIRCLE} valores reales simulados", color=YEL)
    note = f"{len(samples)} muestras de la cadena con paso {decimal(GOOD_STEP)}"
    AX.note(c, 512.225, 0.17, note, color=MUTE)
    return c.render()
