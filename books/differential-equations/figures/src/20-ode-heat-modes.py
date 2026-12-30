"""Capítulo 20: amplitud de los modos 1, 3 y 5 de la aleta frente al tiempo, en escala log."""

from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_pde_model import mode_amplitude
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 320.0
T_END: Final = 10.0
FLOOR: Final = -1
PLOT: Final = Plot(60.0, 28.0, 470.0, 236.0, (0.0, T_END), (FLOOR, 2.0))
MODES: Final = ((1, INK), (3, BLUE), (5, YEL))
STEPS: Final = 200
LEGEND_AT: Final = (330.0, 50.0)


def _decay(k: int) -> list[tuple[float, float]]:
    points = []
    for t in spaced(0.0, T_END, STEPS):
        value = steady(mode_amplitude(k, t))
        if exponent(value) < FLOOR:
            break
        points.append((t, exponent(value)))
    return points


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 11, 2)), decade_ticks(range(FLOOR, 3)), "t (s)",
               "amplitud del modo (K)")
    for k, color in MODES:
        PLOT.curve(c, _decay(k), color=color)
    legend(c, *LEGEND_AT, [(f"modo {k}", color) for k, color in MODES], backdrop=True)
    return c.render()
