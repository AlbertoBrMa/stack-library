"""Capítulo 13: resistencia aparente en el método de caída de potencial frente a la sonda."""

from typing import Final

from figures.inst_model_earth import RA_HOUSE, RHO_SOIL, fall_of_potential
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

DISTANCE: Final = 100.0          # m, del electrodo al electrodo auxiliar de corriente
PROBE_SPAN: Final = (5.0, 95.0)
GOLDEN: Final = 0.618


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0, DISTANCE), (0, 20))
    ax.frame(c, ticks([0, 20, 40, 60, 80, 100]), ticks([0, 5, 10, 15, 20]),
             "distancia de la sonda de tensión al electrodo (m)", "resistencia aparente (Ω)")
    lo, hi = PROBE_SPAN
    xs = [lo + k * (hi - lo) / 200 for k in range(201)]
    ax.function(c, lambda x: fall_of_potential(RA_HOUSE, RHO_SOIL, DISTANCE, x), xs, color=BLUE)
    ax.curve(c, [(0, RA_HOUSE), (DISTANCE, RA_HOUSE)], color=MUTE, dashed=True)
    ax.label(c, 2, 11.3, "RA real = 10 Ω", MUTE)
    probe = GOLDEN * DISTANCE
    c.circle(*ax.px(probe, fall_of_potential(RA_HOUSE, RHO_SOIL, DISTANCE, probe)), 4, fill=YEL)
    ax.label(c, probe - 6, 6.5, "sonda al 62 %", YEL)
    ax.curve(c, [(probe, 0), (probe, RA_HOUSE)], color=YEL, dashed=True)
    ax.label(c, 72, 17, "cerca del auxiliar", BLUE)
    ax.label(c, 6, 3, "cerca del electrodo", BLUE)
    return c.render()
