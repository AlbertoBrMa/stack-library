"""Capítulo 24: RθJA frente al área de cobre, simulación 2D, modelo de lámina y hoja del LM1117."""

from typing import Final

from figures.ode_pde_board_model import BOARD_CELLS, COPPER_CELLS, build, theta_ja
from figures.ode_plot import steady
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
PLOT: Final = Plot(56.0, 28.0, 380.0, 240.0, (0.0, 8.0), (0.0, 150.0))
COPPER_SIDES: Final = (11, 15, 21, 29, 41, BOARD_CELLS)   # celdas por lado, siempre impares
DATASHEET: Final = ((0.0123, 136.0), (0.066, 123.0), (0.3, 84.0), (0.53, 75.0), (0.76, 69.0),
                    (1.0, 66.0))   # tabla 9-2 de la hoja del LM1117 (SNOS412Q)
SHEET_MODEL: Final = ((0.3, 108.0), (0.53, 84.0), (1.0, 64.0), (2.0, 51.0), (4.0, 43.0),
                      (8.0, 41.0))   # modelo de lámina de *Diseño de placas* 19, cobre de 1 oz
DOT_R: Final = 3.5
LEGEND_X: Final = 4.6
LEGEND_Y: Final = (130.0, 116.0, 102.0)


def draw() -> str:
    simulated = [((side / COPPER_CELLS) ** 2, steady(theta_ja(build(copper=side))))
                 for side in COPPER_SIDES]
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(9)), ticks(range(0, 151, 25)), "cobre (in²)", "RθJA (°C/W)")
    PLOT.curve(c, SHEET_MODEL, color=MUTE, dashed=True)
    PLOT.curve(c, simulated, color=BLUE)
    for points, color in ((simulated, BLUE), (DATASHEET, YEL)):
        for x, y in points:
            c.circle(*PLOT.px(x, y), DOT_R, fill=color)
    names = (("simulación 2D", BLUE), ("modelo de lámina", MUTE), ("hoja del LM1117", YEL))
    for (text, color), y in zip(names, LEGEND_Y, strict=True):
        PLOT.label(c, LEGEND_X, y, text, color=color)
    return c.render()
