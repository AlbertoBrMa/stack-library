"""Capítulo 11: curvas QV del nudo N2 con 200, 400 y 600 MW de carga.

Los puntos (tensión de N2 en p.u., reactiva que hay que inyectar en Mvar) son los que calcula
`curva_qv` en el capítulo.
"""

from typing import Final

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

QV200: Final = [
    (0.4, -407.2), (0.45, -430.5), (0.5, -442.3), (0.55, -442.7), (0.6, -431.8), (0.65, -409.5),
    (0.7, -375.8), (0.75, -330.9), (0.8, -274.7), (0.85, -207.2), (0.9, -128.4), (0.95, -38.4),
    (1.0, 63.0), (1.05, 175.7), (1.1, 299.7),
]
QV400: Final = [
    (0.4, -219.2), (0.45, -253.5), (0.5, -273.2), (0.55, -279.6), (0.6, -273.2), (0.65, -254.6),
    (0.7, -223.9), (0.75, -181.4), (0.8, -127.1), (0.85, -61.2), (0.9, 16.4), (0.95, 105.4),
    (1.0, 206.0), (1.05, 318.1), (1.1, 441.7),
]
QV600: Final = [
    (0.4, 83.3), (0.45, 7.3), (0.5, -36.9), (0.55, -59.8), (0.6, -65.5), (0.65, -56.0),
    (0.7, -32.5), (0.75, 4.3), (0.8, 53.9), (0.85, 116.0), (0.9, 190.3), (0.95, 276.7),
    (1.0, 375.0), (1.05, 485.2), (1.1, 607.2),
]


def draw() -> str:
    c = Canvas(600, 380)
    ax = Plot(80, 40, 490, 270, (0.4, 1.1), (-500, 650))
    ax.frame(c, ticks([0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1], 1), ticks(range(-500, 651, 250)),
             "tensión de N2 (p.u.)", "reactiva inyectada en N2 (Mvar)")
    ax.curve(c, [(0.4, 0), (1.1, 0)], color=INK, width=1.0)
    for points, colour in ((QV200, BLUE), (QV400, MUTE), (QV600, YEL)):
        ax.curve(c, points, color=colour)
        bottom = min(points, key=lambda p: p[1])
        c.circle(*ax.px(*bottom), 4, fill=colour)
    c.circle(*ax.px(0.9696, 0), 4, fill=BLUE)
    ax.label(c, 0.66, -470, "200 MW: margen 443 Mvar", BLUE)
    ax.label(c, 0.62, -300, "400 MW: 280 Mvar", MUTE)
    ax.label(c, 0.66, -80, "600 MW: 66 Mvar", YEL)
    ax.label(c, 0.86, -60, "0,970 p.u.", BLUE)
    return c.render()
