"""Capítulo 11: curvas PV del nudo N2, sin compensación y con el condensador de 63 Mvar.

Los puntos (carga de N2 en MW, tensión de N2 en p.u.) se calculan como `curva_pv` en el
capítulo, con la tensión de N2 como dato y el factor de carga como incógnita.
"""

from typing import Final

from figures.grid_model import S_BASE_MVA
from figures.grid_model_flow import pv_curve, ybus
from figures.plot_axes import Plot, ticks
from figures.style import BG, BLUE, YEL
from figures.svg import Canvas

CAPACITOR_MVAR: Final = 63.0
V_STEP: Final = 0.01
SIN: Final = pv_curve(ybus(), [1.0 - V_STEP * k for k in range(61)])
CON: Final = pv_curve(ybus({"N2": CAPACITOR_MVAR / S_BASE_MVA}),
                      [1.04 - V_STEP * k for k in range(65)])


def draw() -> str:
    c = Canvas(600, 370)
    ax = Plot(70, 40, 500, 260, (0, 700), (0.4, 1.1))
    ax.frame(c, ticks(range(0, 701, 100)), ticks([0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1], 1),
             "carga de N2 (MW)", "tensión de N2 (p.u.)")
    for points, colour in ((SIN, BLUE), (CON, YEL)):
        ax.curve(c, points, color=colour)
        nose = max(points)
        c.circle(*ax.px(*nose), 4, fill=colour)
    for x, y, colour in ((200.0, 0.9696, BLUE), (200.0, 1.0, YEL)):
        c.circle(*ax.px(x, y), 4, fill=BG, stroke=colour)
    ax.label(c, 20, 0.86, "sin compensación: 200 MW a 0,970", BLUE)
    ax.label(c, 230, 1.06, "con 63 Mvar: 200 MW a 1,000", YEL)
    ax.label(c, 420, 0.55, "narices: 653 y 671 MW", BLUE)
    ax.label(c, 120, 0.47, "rama inferior: inestable", BLUE)
    return c.render()
