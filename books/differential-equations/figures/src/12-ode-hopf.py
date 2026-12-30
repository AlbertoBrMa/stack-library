"""Capítulo 12: la bifurcación de Hopf del puente de Wien, amplitud frente a la ganancia K0."""

import math
from typing import Final

from figures.calc_common import dot
from figures.ode_phase_model import WIEN_K3
from figures.ode_plot import State, System, rk4, steady
from figures.plot_axes import Plot, sample, ticks
from figures.style import BLUE, INK, STROKE, YEL
from figures.svg import Canvas

THRESHOLD: Final = 3.0
AX: Final = Plot(70, 30, 560, 300, (2.8, 4.0), (0.0, 2.4))
GAINS: Final = (3.05, 3.1, 3.2, 3.4, 3.6, 3.8)
STEP: Final = 0.1                     # tiempo adimensional s = t/(R·C)
STEPS: Final = 8000
LAST: Final = 700                     # 70 unidades, más de un periodo de 2π
CURVE_STEPS: Final = 200


def _model(k0: float) -> System:
    """vp'' - ((K0 - 3) - 3·K3·vp²)·vp' + vp = 0, con el estado (vp, vp')."""
    mu = k0 - THRESHOLD

    def f(_t: float, y: State) -> State:
        v, dv = y
        return (dv, (mu - 3 * WIEN_K3 * v * v) * dv - v)

    return f


def _simulated(k0: float) -> float:
    points = rk4(_model(k0), 0.0, (0.1, 0.0), STEP, STEPS)
    return max(y[0] for _t, y in points[-LAST:])


def _predicted(k0: float) -> float:
    return steady(math.sqrt(4 * (k0 - THRESHOLD) / (3 * WIEN_K3))) if k0 > THRESHOLD else 0.0


def draw() -> str:
    c = Canvas(660, 390)
    AX.frame(c, ticks((2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0), digits=1),
             ticks((0, 0.5, 1, 1.5, 2), digits=1), "ganancia de pequeña señal K₀",
             "amplitud de vp (V)")
    c.line([AX.px(AX.x_range[0], 0.0), AX.px(THRESHOLD, 0.0)], color=BLUE, width=2 * STROKE)
    c.line([AX.px(THRESHOLD, 0.0), AX.px(AX.x_range[1], 0.0)], color=BLUE, dashed=True)
    AX.curve(c, sample(_predicted, THRESHOLD, AX.x_range[1], CURVE_STEPS), color=YEL)
    for k0 in GAINS:
        dot(AX, c, k0, _simulated(k0), color=BLUE)
    dot(AX, c, THRESHOLD, 0.0, color=INK, hollow=True)
    AX.note(c, THRESHOLD + 0.03, 0.25, "Hopf")
    AX.note(c, 3.3, 1.75, "√(4(K₀ \N{MINUS SIGN} 3)/(3K₃))", color=YEL)
    AX.note(c, 2.81, 0.1, "equilibrio estable", color=BLUE)
    AX.note(c, 3.55, 0.12, "equilibrio inestable", color=BLUE)
    return c.render()
