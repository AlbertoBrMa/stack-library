"""Capítulo 6: Iz de un RZ1-K 2x al aire, del balance de calor programado frente a la tabla A."""

import math

from figures.inst_model_cable_heat import iz_free_air
from figures.inst_model_cables import RZ1K_2X_OUTER, table_iz
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

SECTIONS = tuple(RZ1K_2X_OUTER)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 280, (1.2, 20.0), (20.0, 130.0), x_log=True, y_log=True)
    ax.frame(c, ticks(SECTIONS, unit=" mm²"), ticks([20, 30, 50, 80, 120]),
             "sección (escala logarítmica)", "Iz (A), aire a 40 °C, XLPE a 90 °C", x_grid=True)
    model = [(s, iz_free_air(s)) for s in SECTIONS]
    ax.curve(c, model, color=BLUE)
    for s, i in model:
        c.circle(*ax.px(s, i), 3, fill=BLUE)
    table = [(s, table_iz(s, "E", 2, "XLPE")) for s in SECTIONS]
    for s, i in table:
        c.circle(*ax.px(s, i), 4.5, fill=YEL)
    (s0, i0), (s1, i1) = model[0], model[-1]
    slope = math.log(i1 / i0) / math.log(s1 / s0)
    ax.label(c, 1.6, 115, "línea: balance de calor programado", BLUE)
    ax.label(c, 1.6, 100, "puntos amarillos: tabla A, método E", YEL)
    exponent = decimal(round(slope, 2), 2)
    ax.label(c, 4.2, 30, f"pendiente {exponent}: Iz crece como S elevado a", MUTE)
    ax.label(c, 4.2, 26.5, "algo más de 0,6, no como S", MUTE)
    ratio = max(m / t for (_, m), (_, t) in zip(model, table, strict=True))
    ax.label(c, 1.6, 87, f"el modelo da como mucho un {round((ratio - 1) * 100)} % más", MUTE)
    return c.render()
