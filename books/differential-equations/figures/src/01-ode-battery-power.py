"""Capítulo 1: tensión y corriente de la celda de 3,35 Ah con una carga de 5 W constantes."""

from typing import Final

from figures.ode_first_model import CELL_CUTOFF, cell_discharge
from figures.ode_plot import steady
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 520.0
H_END: Final = 2.5
STEP_S: Final = 10.0
EVERY: Final = 2
VOLTS: Final = Plot(70.0, 30.0, 490.0, 180.0, (0.0, H_END), (2.4, 4.3))
AMPS: Final = Plot(70.0, 290.0, 490.0, 160.0, (0.0, H_END), (1.0, 2.2))
HOURS: Final = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    rows = cell_discharge(STEP_S)
    kept = [*rows[::EVERY], rows[-1]]
    VOLTS.frame(c, ticks(HOURS, unit="h"), ticks((2.5, 3.0, 3.5, 4.0), digits=1, unit="V"),
                "tiempo", "tensión en bornes")
    VOLTS.curve(c, [(0.0, CELL_CUTOFF), (H_END, CELL_CUTOFF)], color=MUTE, dashed=True)
    VOLTS.curve(c, [(h, steady(v)) for h, v, _ in kept], color=BLUE)
    VOLTS.label(c, 0.1, 2.62, "corte: 2,5 V", MUTE)
    AMPS.frame(c, ticks(HOURS, unit="h"), ticks((1.0, 1.4, 1.8, 2.2), digits=1, unit="A"),
               "tiempo", "corriente de la celda")
    AMPS.curve(c, [(h, steady(i)) for h, _, i in kept], color=INK)
    return c.render()
