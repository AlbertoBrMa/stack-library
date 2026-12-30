"""Capítulo 23: plano de fases del RLC, sobreamortiguado (1000 Ω) y subamortiguado (20 Ω)."""

from collections.abc import Sequence
from typing import Final

from figures.calc_func import title
from figures.la_svd_rlc_model import (
    R_OVER,
    R_UNDER,
    State,
    eigenvalues,
    eigenvector_slope,
    trajectory,
)
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

MILLI: Final = 1e3
DIGITS: Final = 5
STEP_START: Final = (0.0, -1.0)                 # la desviación del escalón: i = 0, v = -1 V
OVER: Final = Plot(70, 50, 230, 230, (-1.2, 1.2), (-120.0, 120.0))
UNDER: Final = Plot(390, 50, 230, 230, (-1.2, 1.2), (-12.0, 12.0))
OVER_STARTS: Final = ((0.1, -0.9), (-0.1, 0.9), (0.06, -1.1), (-0.06, 1.1), (0.11, -0.4),
                      (-0.11, 0.4))            # (i en A, v en V)
OVER_STEPS: Final = ((0.5e-6, 120), (20e-6, 250))
UNDER_STEPS: Final = ((4e-6, 900),)


def _curve(ax: Plot, c: Canvas, points: Sequence[State], color: str) -> None:
    ax.curve(c, [(round(v, DIGITS), round(MILLI * i, DIGITS)) for i, v in points], color=color)


def _over(c: Canvas) -> None:
    title(c, OVER.left - 40, 14, "R = 1000 Ω: sobreamortiguado")
    OVER.frame(c, ticks((-1, 0, 1)), ticks((-100, 0, 100)), "v (V)", "i (mA)")
    for lam in eigenvalues(R_OVER):
        slope = MILLI * eigenvector_slope(lam.real)
        OVER.curve(c, [(-1.2, -1.2 * slope), (1.2, 1.2 * slope)], color=MUTE, dashed=True)
    for start in OVER_STARTS:
        _curve(OVER, c, trajectory(R_OVER, start, OVER_STEPS), BLUE)
    _curve(OVER, c, trajectory(R_OVER, STEP_START, OVER_STEPS), YEL)


def _under(c: Canvas) -> None:
    title(c, UNDER.left - 40, 14, "R = 20 Ω: subamortiguado")
    UNDER.frame(c, ticks((-1, 0, 1)), ticks((-10, 0, 10)), "v (V)", "i (mA)")
    _curve(UNDER, c, trajectory(R_UNDER, STEP_START, UNDER_STEPS), YEL)


def draw() -> str:
    c = Canvas(650, 340)
    _over(c)
    _under(c)
    return c.render()
