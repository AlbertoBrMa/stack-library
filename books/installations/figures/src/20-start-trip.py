"""Capítulo 20: el arranque directo del motor de referencia frente a sus protecciones."""

from figures.grid_protection import tc_plot
from figures.grid_renewables import shade
from figures.inst_model_loads import (
    GUARD_MAGNETIC,
    I_NAMEPLATE,
    NO_TRIP,
    ThermalRelay,
    start_trajectory,
)
from figures.inst_model_protection import MAGNETIC
from figures.plot_axes import decimal, logspace
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

I_RANGE = (5.0, 1000.0)
T_RANGE = (0.01, 10000.0)
C10 = 10                        # A, automático de curva C que se compara
T_MIN = T_RANGE[0]
CURVE_START = NO_TRIP + 0.001   # el térmico, desde justo por encima de lo que aguanta siempre


def draw() -> str:
    c = Canvas(640, 430)
    ax = tc_plot(c, (80, 40, 520, 320), I_RANGE, T_RANGE, ("corriente (A)", "tiempo (s)"),
                 i_ticks=[5, 10, 20, 50, 100, 200, 500, 1000],
                 t_ticks=[0.01, 0.1, 1, 10, 100, 1000, 10000])
    low, high = MAGNETIC["C"]
    shade(c, ax, low * C10, high * C10, warm=True)
    ax.label(c, 51, 0.03, f"magnético C{C10}", YEL)
    relay = ThermalRelay()
    currents = logspace(I_NAMEPLATE * CURVE_START, GUARD_MAGNETIC, 300)
    curve = [(i, relay.trip_time(i)) for i in currents]
    ax.curve(c, [*curve, (GUARD_MAGNETIC, T_MIN)], color=INK)
    ax.label(c, 12, 2500, f"térmico clase 10 a {decimal(I_NAMEPLATE)} A", INK)
    ax.label(c, 140, 0.3, f"magnético {decimal(GUARD_MAGNETIC)} A", INK)
    start = [(i, t) for i, t in start_trajectory() if t >= T_MIN]
    ax.curve(c, start, color=BLUE, width=2.5)
    ax.label(c, 6, 0.05, "arranque directo", BLUE)
    ax.note(c, 7.3, 1.6, "7,3 A", color=MUTE)
    return c.render()

