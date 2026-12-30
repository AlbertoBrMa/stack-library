"""Capítulo 8: y'(t) = -k·y(t - 1) para tres valores de k, alrededor del límite π/2."""

from typing import Final

from figures.calc_labels import legend
from figures.ode_osc_model import delayed_decay
from figures.ode_plot import trajectory
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

H: Final = 1e-3
T_END: Final = 20.0
EVERY: Final = 20
PLOT: Final = Plot(60.0, 95.0, 560.0, 240.0, (0.0, T_END), (-3.0, 3.0))
CASES: Final = ((1.0, BLUE, "k = 1: se apaga"), (1.5, INK, "k = 1,5: apenas se apaga"),
                (2.0, YEL, "k = 2: crece"))


def draw() -> str:
    c = Canvas(660.0, 400.0)
    PLOT.frame(c, ticks((0, 5, 10, 15, 20)), ticks((-3, -2, -1, 0, 1, 2, 3)), "t", "y")
    for k, color, _ in CASES:
        y = delayed_decay(k, 1.0, H, T_END)
        trajectory(c, PLOT, [(n * H, round(v, 9)) for n, v in enumerate(y)][::EVERY], color=color)
    legend(c, 90.0, 18.0, [(name, color) for _, color, name in CASES], row=18.0,
           backdrop=True)
    return c.render()
