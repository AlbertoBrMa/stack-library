"""Capítulo 16: trazas de mu en tres cadenas de Metropolis-Hastings con pasos 0,002, 0,03 y 0,3."""

from statistics import fmean
from typing import Final

from figures.plot_axes import Plot, ticks
from figures.prob_stat_bayes_model import BURN_IN, GOOD_STEP, acceptance, metropolis
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

STEPS: Final = (0.002, GOOD_STEP, 0.3)
SHOWN: Final = 2000
PANEL_H: Final = 110
GAP: Final = 40
TOP: Final = 30
MU_RANGE: Final = (512.2, 512.4)


def _panel(c: Canvas, top: float, step: float, *, last: bool, centre: float) -> None:
    ax = Plot(80, top, 520, PANEL_H, (0.0, float(SHOWN)), MU_RANGE)
    chain = metropolis(step)
    x_ticks = ticks((0, 500, 1000, 1500, 2000)) if last else []
    ax.frame(c, x_ticks, ticks((512.2, 512.3, 512.4), digits=1),
             "iteración" if last else "", "\N{GREEK SMALL LETTER MU} (LSB)")
    c.line([ax.px(0.0, centre), ax.px(float(SHOWN), centre)], color=YEL, width=1.5)
    ax.curve(c, [(float(i), mu) for i, (mu, _) in enumerate(chain[:SHOWN])], color=BLUE,
             width=1.0)
    share = round(100 * acceptance(chain))
    text = f"paso {step:g}, aceptación {share} %".replace(".", ",")
    ax.note(c, 1990.0, 512.37, text, color=INK, anchor="end")


def draw() -> str:
    c = Canvas(640, TOP + 3 * PANEL_H + 2 * GAP + 60)
    good = metropolis(GOOD_STEP)[BURN_IN:]
    centre = fmean(mu for mu, _ in good)
    for k, step in enumerate(STEPS):
        _panel(c, TOP + k * (PANEL_H + GAP), step, last=k == len(STEPS) - 1, centre=centre)
    return c.render()
