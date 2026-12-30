"""Capítulo 25: la descarga del RC con Euler; estable, oscilante e inestable según el paso.

Dos gráficas, una encima de otra: arriba, los pasos que no explotan, con su escala; abajo, el
que sí, con una escala diez veces mayor.
"""

from typing import Final

from figures.calc_model_rc import V_SOURCE, rc_discharging_rate
from figures.calc_vector import polyline
from figures.calc_vector_ode import euler
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 520.0
T_END: Final = 15.0
TOP: Final = Plot(60.0, 30.0, 500.0, 170.0, (0.0, T_END), (-4.0, 6.0))
BOTTOM: Final = Plot(60.0, 290.0, 500.0, 170.0, (0.0, T_END), (-40.0, 60.0))
RUNS: Final = (
    (TOP, 0.5, BLUE, "h = 0,5 s: baja sin oscilar", (4.0, 3.3)),
    (TOP, 1.5, MUTE, "h = 1,5 s: oscila y se apaga", (4.0, -2.6)),
    (BOTTOM, 2.5, YEL, "h = 2,5 s: oscila y crece", (1.0, 40.0)),
)


def steps(h: float) -> int:
    return int(T_END / h)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    x_ticks = ticks(range(0, 16, 5), unit="s")
    TOP.frame(c, x_ticks, ticks(range(-4, 7, 2), unit="V"), "tiempo t (τ = 1 s)", "tensión v")
    BOTTOM.frame(c, x_ticks, ticks(range(-40, 61, 20), unit="V"), "tiempo t (τ = 1 s)",
                 "tensión v")
    for plot, h, color, text, (x, y) in RUNS:
        points = euler(rc_discharging_rate, 0.0, V_SOURCE, h, steps(h))
        polyline(c, plot, points, color=color, dots=True)
        plot.label(c, x, y, text, color)
    return c.render()
