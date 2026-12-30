"""Capítulo 7: potencia en la carga de un generador de 10 V y 50 Ω frente a la resistencia."""

from figures.calc_common import dot
from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

V_SOURCE = 10.0          # V en vacío
R_SOURCE = 50.0          # Ω de salida del generador
SPAN = (2.0, 2000.0)     # Ω
OHM_TICKS = (2, 5, 20, 50, 200, 500, 2000)


def power(r: float) -> float:
    return V_SOURCE**2 * r / (R_SOURCE + r) ** 2


def efficiency(r: float) -> float:
    return r / (R_SOURCE + r)


def draw() -> str:
    c = Canvas(600, 380)
    ax = Plot(80, 40, 470, 270, SPAN, (0.0, 1.0), x_log=True)
    ax.frame(c, ticks(OHM_TICKS, unit="Ω"), ticks([0, 0.25, 0.5, 0.75, 1.0], 2),
             "resistencia de carga R", "potencia en la carga (W) y rendimiento", x_grid=True)
    rs = logspace(*SPAN, 300)
    ax.function(c, power, rs, color=BLUE)
    ax.function(c, efficiency, rs, color=MUTE, dashed=True)
    dot(ax, c, R_SOURCE, power(R_SOURCE), color=BLUE)
    dot(ax, c, R_SOURCE, efficiency(R_SOURCE), color=MUTE)
    ax.label(c, 2.3, 0.7, "P(R): máximo de 0,5 W en R = 50 Ω", BLUE)
    ax.label(c, 120, 0.9, "rendimiento R/(R + r)", MUTE)
    ax.label(c, 55, 0.4, "50 % en el máximo", INK)
    return c.render()
