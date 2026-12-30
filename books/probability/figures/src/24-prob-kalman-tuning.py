"""Capítulo 24: el error real y el diagnóstico de la innovación frente al ruido de proceso q_d."""

from typing import Final

from figures.calc_labels import pow10_label
from figures.la_logplot import decade_ticks, exponent
from figures.ode_plot import steady
from figures.plot_axes import Plot, logspace, ticks
from figures.prob_est_kalman_model import (
    BEST_Q,
    diagnostics,
    estimate,
    measure,
    profile,
    rms,
    simulate_motor,
)
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

LOG_Q: Final = (-6.0, -2.0)
POINTS: Final = 17
ERROR: Final = Plot(70, 30, 560, 110, LOG_Q, (0.0, 0.7))
NIS: Final = Plot(70, 225, 560, 110, LOG_Q, (-0.5, 1.0))
LAG: Final = Plot(70, 420, 560, 110, LOG_Q, (-0.4, 1.0))
Q_TICKS: Final = decade_ticks(range(-6, -1))
Q_NAME: Final = "ruido de proceso q_d (V² por muestra)"


def _sweep() -> list[tuple[float, float, float, float]]:
    volts, loads = profile()
    motor = simulate_motor(volts, loads)
    measured = [measure(s.theta) for s in motor]
    speed = [s.omega for s in motor]
    rows = []
    for q in logspace(1e-6, 1e-2, POINTS):
        result = estimate(measured, volts, q)
        nis, lag = diagnostics(result)
        rows.append((exponent(q), rms([s[1] for s in result.states], speed), nis, lag))
    return rows


def draw() -> str:
    c = Canvas(660, 600)
    rows = _sweep()
    best = exponent(BEST_Q)
    panels = ((ERROR, ticks((0, 0.2, 0.4, 0.6), digits=1), "error real de la velocidad (rad/s)"),
              (NIS, decade_ticks((0, 1)), "NIS de la innovación (escala logarítmica)"),
              (LAG, ticks((0, 0.5, 1), digits=1), "autocorrelación a un paso de la innovación"))
    for ax, y_ticks, name in panels:
        ax.frame(c, Q_TICKS, y_ticks, Q_NAME, name)
        c.line([ax.px(best, ax.y_range[0]), ax.px(best, ax.y_range[1])], color=MUTE, width=THIN,
               dashed=True)
    ERROR.curve(c, [(q, steady(e)) for q, e, _, _ in rows], color=BLUE)
    NIS.curve(c, [(q, exponent(steady(n))) for q, _, n, _ in rows], color=BLUE)
    LAG.curve(c, [(q, steady(r)) for q, _, _, r in rows], color=YEL)
    LAG.curve(c, [(LOG_Q[0], 0.0), (LOG_Q[1], 0.0)], color=MUTE)
    ERROR.label(c, best + 0.05, 0.62, f"q_d = {pow10_label(round(best))}: mínimo del error",
                color=MUTE)
    NIS.label(c, -3.0, 0.3, "NIS = 1", color=MUTE)
    return c.render()
