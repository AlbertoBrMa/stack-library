"""Capítulo 17: diferencial S de 300 mA sobre uno general de 30 mA (UNE-EN 61008 y 61009)."""

from figures.grid_protection import tc_plot
from figures.inst_model_earth import RA_SHOP, RCD_S_MIN_FLOOR, rcd_max_edge, rcd_s_edges, tt_fault
from figures.inst_protection import band
from figures.plot_axes import decimal
from figures.style import BLUE, INK, MUTE, STROKE
from figures.svg import Canvas

I_RANGE = (0.01, 10.0)
T_RANGE = (0.01, 1.0)
GENERAL_A, SELECTIVE_A = 0.03, 0.3
FAULT_A = tt_fault(ra=RA_SHOP)[0]


def draw() -> str:
    c = Canvas(640, 420)
    ax = tc_plot(c, (70, 40, 540, 300), I_RANGE, T_RANGE,
                 ("corriente diferencial (A)", "tiempo (s)"),
                 i_ticks=[0.01, 0.03, 0.1, 0.3, 1, 3, 10],
                 t_ticks=[0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1])
    s_min, s_max = rcd_s_edges(SELECTIVE_A, I_RANGE[1])
    band(c, ax, s_min, s_max, fill=BLUE, stroke=BLUE, width=STROKE)
    ax.curve(c, rcd_max_edge(GENERAL_A, I_RANGE[1]), color=INK, width=2.5)
    ax.curve(c, [(FAULT_A, 0.011), (FAULT_A, 0.9)], color=MUTE, dashed=True)
    ax.label(c, 0.011, 0.022, f"general de {GENERAL_A * 1000:.0f} mA: tiempo máximo de corte",
             INK)
    ax.label(c, 0.17, 0.75, f"tipo S de {SELECTIVE_A * 1000:.0f} mA", BLUE)
    ax.label(c, 1.6, 0.028, f"las dos tocan {decimal(RCD_S_MIN_FLOOR)} s", INK)
    ax.label(c, 1.0, 0.75, f"defecto franco: {decimal(round(FAULT_A, 1), 1)} A", MUTE)
    return c.render()
