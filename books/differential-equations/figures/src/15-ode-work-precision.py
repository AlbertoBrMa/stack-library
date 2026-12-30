"""Capítulo 15: error tras una vuelta de la órbita de Kepler frente a las evaluaciones de f.

RK4 de paso fijo frente a Fehlberg 4(5) y Dormand-Prince 5(4) con varias tolerancias. Los dos
ejes van en el exponente (`la_logplot`) para no depender de la libm.
"""

from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_num_rk import (
    DORMAND_PRINCE,
    FEHLBERG,
    KEPLER_PERIOD,
    KEPLER_START,
    EmbeddedTableau,
    adaptive,
    kepler,
    orbit_error,
)
from figures.ode_plot import State, rk4_step
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

FIXED_STEPS: Final = (1000, 2000, 4000, 8000, 16000)
RK4_STAGES: Final = 4
TOLERANCES: Final = tuple(float(f"1e-{k}") for k in range(4, 12))
PLOT: Final = Plot(80.0, 30.0, 480.0, 320.0, (2.0, 5.0), (-10.0, 0.0))


def fixed_rk4(steps: int) -> tuple[float, float]:
    """(log10 evaluaciones, log10 error) de RK4 con `steps` pasos iguales."""
    h = KEPLER_PERIOD / steps
    y: State = KEPLER_START
    for k in range(steps):
        y = rk4_step(kepler, k * h, y, h)
    return exponent(RK4_STAGES * steps), exponent(orbit_error(y))


def adaptive_points(tab: EmbeddedTableau) -> list[tuple[float, float]]:
    points = []
    for tol in TOLERANCES:
        run = adaptive(kepler, 0.0, KEPLER_START, KEPLER_PERIOD, tab, tol)
        points.append((exponent(run.evaluations), exponent(orbit_error(run.points[-1][1]))))
    return points


def draw() -> str:
    c = Canvas(620, 410)
    PLOT.frame(c, decade_ticks(range(2, 6)), decade_ticks(range(-10, 1, 2)),
               "evaluaciones de f", "error tras una vuelta", x_grid=True)
    series = (
        ([fixed_rk4(n) for n in FIXED_STEPS], MUTE, "RK4, paso fijo"),
        (adaptive_points(FEHLBERG), YEL, "Fehlberg 4(5)"),
        (adaptive_points(DORMAND_PRINCE), BLUE, "Dormand-Prince 5(4)"),
    )
    for points, color, _ in series:
        PLOT.curve(c, points, color=color)
        dots(PLOT, c, points, color=color)
    legend(c, PLOT.left + 310, PLOT.top + 12, [(text, color) for _, color, text in series],
           backdrop=True)
    PLOT.note(c, 2.15, -9.3, "adaptativos: tolerancias de 10⁻⁴ a 10⁻¹¹ (de izquierda a derecha)",
              color=MUTE)
    return c.render()
