"""Capítulo 26: las medidas con ruido, la curva ajustada y los residuos del ajuste."""

from typing import Final

from figures.calc_common import dot
from figures.calc_vector_fit import (
    TAU_TRUE,
    V_TRUE,
    gauss_newton_path,
    measurements,
    model,
)
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 520.0
T_END: Final = 4.0
TOP: Final = Plot(70.0, 30.0, 490.0, 250.0, (0.0, T_END), (0.0, 6.0))
BOTTOM: Final = Plot(70.0, 350.0, 490.0, 120.0, (0.0, T_END), (-0.2, 0.2))
START: Final = (4.0, 0.5)
ITERATIONS: Final = 8
DOT_R: Final = 2.5
RESIDUAL_TICKS: Final = (-0.2, -0.1, 0, 0.1, 0.2)


def draw() -> str:
    data = measurements()
    v_fit, tau_fit = gauss_newton_path(data, START, ITERATIONS)[-1]
    c = Canvas(WIDTH, HEIGHT)
    TOP.frame(c, ticks(range(5), unit="s"), ticks(range(7), unit="V"), "tiempo t", "tensión v")
    TOP.function(c, lambda t: model(t, V_TRUE, TAU_TRUE), color=MUTE, dashed=True)
    TOP.function(c, lambda t: model(t, v_fit, tau_fit), color=BLUE)
    for t, v in data:
        dot(TOP, c, t, v, color=INK, r=DOT_R)
    TOP.label(c, 1.2, 2.6, f"ajuste: V = {decimal(v_fit, 3)} V, τ = {decimal(tau_fit, 3)} s", BLUE)
    true_text = (f"verdadera (discontinua, debajo): V = {decimal(V_TRUE)} V,"
                 f" τ = {decimal(TAU_TRUE)} s")
    TOP.label(c, 1.2, 1.9, true_text, MUTE)
    BOTTOM.frame(c, ticks(range(5), unit="s"), ticks(RESIDUAL_TICKS, unit="V"), "tiempo t",
                 "residuos: medida \N{MINUS SIGN} ajuste")
    for t, v in data:
        r = v - model(t, v_fit, tau_fit)
        c.line([BOTTOM.px(t, 0.0), BOTTOM.px(t, r)], color=INK, width=THIN)
        dot(BOTTOM, c, t, r, color=INK, r=DOT_R)
    return c.render()
