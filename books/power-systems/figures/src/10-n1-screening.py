"""Capítulo 10: carga de la línea más cargada tras abrir cada línea, en continua y en alterna.

Los valores son los que imprime el capítulo (`n1_continua` y `n1_alterna`).
"""

from figures.grid_flow import grouped_bars, legend
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

OUTAGES = ["L12", "L13", "L24", "L34", "L35", "L45"]
DC = [78.7, 78.7, 52.5, 68.8, 59.3, 54.8]
AC = [100.3, 84.3, 58.8, 78.3, 66.0, 59.3]


def draw() -> str:
    c = Canvas(600, 350)
    ax = Plot(70, 50, 500, 230, (-0.5, len(OUTAGES) - 0.5), (0, 120))
    ax.frame(c, [], ticks(range(0, 121, 20), unit="%"), "línea abierta",
             "carga de la línea más cargada")
    grouped_bars(c, ax, OUTAGES, [(YEL, DC), (BLUE, AC)])
    ax.curve(c, [(-0.5, 100), (len(OUTAGES) - 0.5, 100)], color=MUTE, dashed=True)
    legend(c, 300, 20, [(YEL, "continua"), (BLUE, "alterna")])
    return c.render()
