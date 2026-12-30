"""Capítulo 1: soluciones del disipador con 10 W desde cuatro temperaturas iniciales."""

from functools import partial
from typing import Final

from figures.calc_labels import legend
from figures.ode_first_model import AMBIENT_C, HEATSINK_POWER, HEATSINK_RTH, heatsink_temperature
from figures.ode_model_ref import THERMAL_TAU1
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 360.0
T_END: Final = 1500.0
PLOT: Final = Plot(70.0, 30.0, 490.0, 260.0, (0.0, T_END), (0.0, 110.0))
STARTS: Final = ((25.0, BLUE), (50.0, INK), (100.0, YEL))
STEPS: Final = 150
LEGEND_AT: Final = (380.0, 210.0)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 1501, 300), unit="s"), ticks(range(0, 101, 20), unit="°C"),
               f"tiempo t (τ = {decimal(THERMAL_TAU1)} s)", "temperatura del disipador T")
    final = AMBIENT_C + HEATSINK_POWER * HEATSINK_RTH
    PLOT.curve(c, [(0.0, final), (T_END, final)], color=MUTE, dashed=True)
    rows = []
    for start, color in STARTS:
        PLOT.curve(c, sample(partial(heatsink_temperature, start=start), 0.0, T_END, STEPS),
                   color=color)
        rows.append((f"T(0) = {decimal(start)} °C", color))
    rows.append((f"equilibrio: {decimal(final)} °C", MUTE))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
