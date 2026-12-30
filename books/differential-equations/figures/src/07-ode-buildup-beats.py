"""Capítulo 7: el electrolítico forzado desde el reposo, en resonancia y al 90 % de ω0."""

import math
from typing import Final

from figures.ode_osc_model import cap_parameters, forced_from_rest, response
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

MS: Final = 1e-3
T_END: Final = 300.0
STEPS: Final = 6000
TOP: Final = Plot(60.0, 30.0, 560.0, 170.0, (0.0, T_END), (-27.0, 27.0))
BOTTOM: Final = Plot(60.0, 270.0, 560.0, 170.0, (0.0, T_END), (-12.0, 12.0))
DETUNED: Final = 0.9
T_TICKS: Final = (0, 50, 100, 150, 200, 250, 300)


def _panel(c: Canvas, plot: Plot, ratio: float, y_ticks: tuple[int, ...]) -> None:
    w0, zeta = cap_parameters()
    plot.frame(c, ticks(T_TICKS), ticks(y_ticks), "t (ms)", "x / x estática")
    times = spaced(0.0, T_END, STEPS)
    plot.curve(c, [(t, forced_from_rest(zeta, w0, ratio * w0, t * MS)) for t in times],
               color=BLUE, width=THIN)
    amplitude = steady(abs(response(zeta, ratio)))
    for sign in (1.0, -1.0):
        c.line([plot.px(0.0, sign * amplitude), plot.px(T_END, sign * amplitude)], color=YEL,
               dashed=True)


def draw() -> str:
    c = Canvas(660.0, 500.0)
    _panel(c, TOP, 1.0, (-25, 0, 25))
    w0, zeta = cap_parameters()
    envelope = [(t, steady(abs(response(zeta, 1.0)) * (1 - math.exp(-zeta * w0 * t * MS))))
                for t in spaced(0.0, T_END, 300)]
    TOP.curve(c, envelope, color=MUTE, dashed=True)
    TOP.note(c, 5.0, 22.0, "Q·(1 − e^(−σt))", color=MUTE)  # noqa: RUF001
    _panel(c, BOTTOM, DETUNED, (-10, -5, 0, 5, 10))
    BOTTOM.note(c, T_END, 13.0, "ω = 0,9·ω0", color=MUTE, anchor="end")
    TOP.note(c, T_END, 29.0, "ω = ω0 (resonancia)", color=MUTE, anchor="end")
    return c.render()
