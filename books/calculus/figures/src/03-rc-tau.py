"""Capítulo 3: carga y descarga del RC de referencia con sus marcas en cada constante de tiempo."""

from typing import Final

from figures.calc_common import dot
from figures.calc_func import guides
from figures.calc_labels import legend
from figures.calc_model_rc import (
    TAU_S,
    V_SOURCE,
    rc_charge_slope,
    rc_charge_voltage,
    rc_discharge_voltage,
)
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

TAUS: Final = (1, 2, 3, 4, 5)


def percent(v: float) -> str:
    """Fracción de la tensión de la fuente, en % con una cifra decimal: «63,2 %»."""
    return f"{decimal(100 * v / V_SOURCE, 1)} %"


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(60, 30, 420, 240, (0.0, 5 * TAU_S), (0.0, 5.5))
    ax.frame(c, ticks(TAUS, unit="τ"), ticks((0, 1, 2, 3, 4, 5)), "t (τ = 1 s)", "v (V)",
             x_grid=True)
    ax.curve(c, [(0.0, 0.0), (TAU_S, rc_charge_slope(0.0) * TAU_S)], color=MUTE, dashed=True)
    ax.function(c, rc_charge_voltage, color=BLUE)
    ax.function(c, rc_discharge_voltage, color=YEL)
    for f in (rc_charge_voltage, rc_discharge_voltage):
        guides(ax, c, TAU_S, f(TAU_S))
        dot(ax, c, TAU_S, f(TAU_S), color=BLUE if f is rc_charge_voltage else YEL)
    charged, discharged = rc_charge_voltage(TAU_S), rc_discharge_voltage(TAU_S)
    ax.note(c, TAU_S + 0.1, charged - 0.3, percent(charged), color=BLUE)
    ax.note(c, TAU_S + 0.1, discharged + 0.3, percent(discharged), color=YEL)
    ax.note(c, 5 * TAU_S - 0.05, V_SOURCE - 0.3, percent(rc_charge_voltage(5 * TAU_S)), color=BLUE,
            anchor="end")
    rows = [("carga", BLUE), ("descarga", YEL), ("pendiente inicial", MUTE)]
    legend(c, 500, 60, rows)
    return c.render()
