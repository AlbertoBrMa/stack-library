"""Capítulo 24: residuo relativo de Jacobi, Gauss-Seidel y el gradiente conjugado en la caja."""

from typing import Final

from figures.la_logplot import decade_ticks, exponent, log_points
from figures.la_svd_iter_model import cg_history, relaxation_history
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

INTERVALS: Final = 16
BOTTOM_EXPONENT: Final = -7
LABEL_LIFT: Final = 0.35


def _curve(ax: Plot, c: Canvas, history: list[float], color: str, name: str) -> None:
    ax.curve(c, log_points(enumerate(history)), color=color)
    last = len(history) - 1
    ax.label(c, last - 40, exponent(history[-1]) + LABEL_LIFT, f"{name}: {last}", color)


def draw() -> str:
    c = Canvas(620, 340)
    ax = Plot(80, 30, 500, 240, (0.0, 700.0), (float(BOTTOM_EXPONENT), 0.0))
    ax.frame(c, ticks((0, 100, 200, 300, 400, 500, 600, 700)),
             decade_ticks(range(BOTTOM_EXPONENT, 1)), "iteración",
             "residuo relativo (escala logarítmica)")
    _curve(ax, c, relaxation_history(INTERVALS, in_place=False), MUTE, "Jacobi")
    _curve(ax, c, relaxation_history(INTERVALS, in_place=True), INK, "Gauss-Seidel")
    _curve(ax, c, cg_history(INTERVALS)[1], BLUE, "gradiente conjugado")
    return c.render()
