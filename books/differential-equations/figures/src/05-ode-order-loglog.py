"""Capítulo 5: error frente al paso de Euler, Heun y RK4 en el oscilador, en log-log."""

import math
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_first_rk import EULER, HEUN, RK4, Tableau, final_error
from figures.ode_plot import State, steady
from figures.plot_axes import Plot
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 400.0
T_END: Final = 2.0
STEPS: Final = (10, 20, 40, 80, 160)
PLOT: Final = Plot(80.0, 30.0, 470.0, 290.0, (-2.0, 0.0), (-11.0, 0.0))
METHODS: Final = ((EULER, YEL, 1), (HEUN, INK, 2), (RK4, BLUE, 4))
LEGEND_AT: Final = (360.0, 262.0)
EXACT_DIGITS: Final = 15     # muy por debajo del error de RK4 que se dibuja (≈ 1e-10)
EXACT: Final = (steady(math.cos(T_END), EXACT_DIGITS), steady(-math.sin(T_END), EXACT_DIGITS))


def spring(_t: float, y: State) -> State:
    return (y[1], -y[0])


def series(tableau: Tableau) -> list[tuple[float, float]]:
    return [(exponent(T_END / n), exponent(final_error(tableau, spring, 0.0, (1.0, 0.0), T_END,
                                                       n, EXACT)))
            for n in STEPS]


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, decade_ticks(range(-2, 1)), decade_ticks(range(-10, 1, 2)),
               "paso h (escala logarítmica)", "error en t = 2 (escala logarítmica)", x_grid=True)
    rows = []
    for tableau, color, order in METHODS:
        dots(PLOT, c, series(tableau), color=color, joined=True)
        rows.append((f"{tableau.name}: pendiente {order}", color))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
