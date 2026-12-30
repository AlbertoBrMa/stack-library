"""Capítulo 4: diagrama de bifurcación del IRLZ44N sin disipador (ΔT de equilibrio frente a I)."""

from typing import Final

from figures.calc_common import dot
from figures.ode_first_model import (
    AMBIENT_C,
    MOSFET_K,
    MOSFET_TJ_MAX,
    mosfet_critical_current,
    mosfet_equilibrium_current,
)
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 380.0
PLOT: Final = Plot(70.0, 30.0, 480.0, 280.0, (0.0, 8.0), (0.0, 600.0))
RISE_MAX: Final = 600.0
TJ_MAX_RISE: Final = MOSFET_TJ_MAX - AMBIENT_C
STEPS: Final = 120
CURVE_W: Final = 2.5


def branch(lo: float, hi: float) -> list[tuple[float, float]]:
    return [(mosfet_equilibrium_current(d), d) for d in spaced(lo, hi, STEPS)]


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(9), unit="A"), ticks(range(0, 601, 100), unit="K"),
               "corriente I", "subida de equilibrio ΔT")
    fold = steady(1 / MOSFET_K)
    critical = steady(mosfet_critical_current())
    PLOT.curve(c, [(0.0, TJ_MAX_RISE), (8.0, TJ_MAX_RISE)], color=INK, dashed=True, width=1.0)
    PLOT.label(c, 0.2, TJ_MAX_RISE + 25, f"Tj = {decimal(MOSFET_TJ_MAX)} °C", INK)
    PLOT.curve(c, branch(0.0, fold), color=BLUE, width=CURVE_W)
    PLOT.curve(c, branch(fold, RISE_MAX), color=MUTE, dashed=True, width=CURVE_W)
    dot(PLOT, c, critical, fold, color=INK)
    PLOT.label(c, critical - 2.9, fold + 40, f"silla-nodo: {decimal(critical, 2)} A", INK)
    PLOT.label(c, 6.95, 420.0, "desbocamiento", MUTE)
    PLOT.label(c, 3.0, 60.0, "estable", BLUE)
    PLOT.label(c, 3.0, 480.0, "inestable", MUTE)
    return c.render()
