"""Capítulo 1: la energía de una descarga a 1 A es el área bajo la tensión de la celda."""

from typing import Final

from figures.calc_common import shade_under
from figures.calc_func_model import CELL_CURRENT_A, CELL_HOURS, CELL_NOMINAL_V, cell_voltage
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE
from figures.svg import Canvas

ENERGY_STEPS: Final = 1200


def energy_wh() -> float:
    dt = CELL_HOURS / ENERGY_STEPS
    return sum(cell_voltage((k + 0.5) * dt) * CELL_CURRENT_A * dt for k in range(ENERGY_STEPS))


def draw() -> str:
    c = Canvas(600, 330)
    ax = Plot(80, 40, 470, 220, (0.0, CELL_HOURS), (0.0, 4.5))
    ax.frame(c, ticks((0, 0.5, 1, 1.5, 2), unit="h"), ticks((0, 1, 2, 3, 4)),
             "tiempo de descarga a 1 A", "tensión de la celda (V)")
    shade_under(ax, c, cell_voltage, (0.0, CELL_HOURS), fill=BLUE_BG)
    ax.function(c, cell_voltage, color=INK)
    ax.curve(c, [(0.0, CELL_NOMINAL_V), (CELL_HOURS, CELL_NOMINAL_V)], color=MUTE, dashed=True)
    ax.label(c, 0.5, 1.8, f"área = energía = {decimal(round(energy_wh(), 1))} Wh", BLUE)
    ax.label(c, 0.15, 3.42, f"{decimal(CELL_NOMINAL_V)} V nominales", MUTE)
    return c.render()
