"""Capítulo 21: error en el centro de la aleta a los 2 s frente al paso, Euler implícito y CN."""

from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_pde_model import LENGTH, cooling_series
from figures.ode_pde_numeric import semidiscrete, theta_run
from figures.ode_plot import steady
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
NODES: Final = 19
T_FINAL: Final = 2.0
STEPS: Final = (0.05, 0.1, 0.2, 0.4)
METHODS: Final = ((1.0, INK, "Euler implícito"), (0.5, BLUE, "Crank-Nicolson"))
PLOT: Final = Plot(70.0, 28.0, 450.0, 240.0, (exponent(0.04), exponent(0.5)), (-4.0, 0.0))
LEGEND_AT: Final = (330.0, 200.0)
X_TICKS: Final = ((exponent(0.05), "0,05"), (exponent(0.1), "0,1"), (exponent(0.2), "0,2"),
                  (exponent(0.4), "0,4"))


def _errors(theta: float) -> list[tuple[float, float]]:
    exact = semidiscrete(NODES, T_FINAL)[NODES // 2]
    return [(exponent(dt), exponent(steady(abs(theta_run(NODES, dt, T_FINAL, theta)[NODES // 2]
                                                - exact)))) for dt in STEPS]


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, X_TICKS, decade_ticks(range(-4, 1)), "paso Δt (s)", "error en el centro (K)")
    grid_error = steady(abs(semidiscrete(NODES, T_FINAL)[NODES // 2]
                            - cooling_series(LENGTH / 2, T_FINAL)))
    level = exponent(grid_error)
    PLOT.curve(c, [(PLOT.x_range[0], level), (PLOT.x_range[1], level)], color=MUTE)
    PLOT.note(c, exponent(0.045), level + 0.12, "error de la rejilla", color=MUTE)
    for theta, color, _ in METHODS:
        dots(PLOT, c, _errors(theta), color=color, joined=True)
    legend(c, *LEGEND_AT, [(name, color) for _, color, name in METHODS], backdrop=True)
    return c.render()
