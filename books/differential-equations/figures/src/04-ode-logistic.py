"""Capítulo 4: soluciones de la logística y' = y·(1 - y) desde cuatro valores iniciales."""

from functools import partial
from typing import Final

from figures.calc_labels import legend
from figures.ode_first_model import LOGISTIC_K, logistic
from figures.plot_axes import Plot, decimal, sample, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 360.0
T_END: Final = 10.0
PLOT: Final = Plot(60.0, 30.0, 500.0, 260.0, (0.0, T_END), (0.0, 1.5))
STARTS: Final = ((0.01, BLUE), (0.2, INK), (1.5, YEL))
STEPS: Final = 200
CURVE_W: Final = 2.5
LEGEND_AT: Final = (400.0, 200.0)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 11, 2)), ticks((0.0, 0.5, 1.0, 1.5)),
               "tiempo t (en unidades de 1/r)", "y = N/K")
    PLOT.curve(c, [(0.0, LOGISTIC_K), (T_END, LOGISTIC_K)], color=MUTE, dashed=True)
    PLOT.curve(c, [(0.0, 0.0), (T_END, 0.0)], color=INK, width=CURVE_W)
    rows = []
    for start, color in STARTS:
        PLOT.curve(c, sample(partial(logistic, start=start), 0.0, T_END, STEPS), color=color,
                   width=CURVE_W)
        rows.append((f"y(0) = {decimal(start)}", color))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
