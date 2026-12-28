"""Capítulo 10: potencia activa de cada línea según el flujo en alterna y en continua.

Los valores son los que imprime el capítulo (alterna: pandapower, en el nudo de origen).
"""

from figures.grid_flow import grouped_bars, legend
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

LINES = ["L12", "L13", "L24", "L34", "L35", "L45"]
AC = [214.2, 93.0, 10.4, 151.1, 90.7, 10.1]
DC = [210.5, 89.5, 10.5, 149.7, 89.9, 10.1]


def draw() -> str:
    c = Canvas(600, 340)
    ax = Plot(70, 50, 500, 230, (-0.5, len(LINES) - 0.5), (0, 250))
    ax.frame(c, [], ticks(range(0, 251, 50)), "", "potencia activa (MW)")
    grouped_bars(c, ax, LINES, [(BLUE, AC), (YEL, DC)])
    legend(c, 300, 20, [(BLUE, "alterna"), (YEL, "continua")])
    return c.render()
