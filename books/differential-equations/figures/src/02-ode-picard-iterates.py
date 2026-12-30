"""Capítulo 2: las iteradas de Picard de y' = y, y(0) = 1, frente a e^t."""

import math
from functools import partial
from typing import Final

from figures.calc_labels import legend
from figures.ode_plot import steady
from figures.plot_axes import Plot, sample, ticks
from figures.style import BLUE, INK, MUTE, STROKE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 380.0
PLOT: Final = Plot(60.0, 30.0, 500.0, 280.0, (0.0, 2.0), (0.0, 8.0))
ITERATES: Final = 5
STEPS: Final = 80
EXACT_W: Final = 3.0
LEGEND_AT: Final = (90.0, 60.0)


def iterate(n: int, t: float) -> float:
    """y_n(t) = Σ t^k/k! para k = 0…n."""
    return sum(t**k / math.factorial(k) for k in range(n + 1))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks((0.0, 0.5, 1.0, 1.5, 2.0)), ticks(range(0, 9, 2)), "t", "y")
    PLOT.curve(c, sample(lambda t: steady(math.exp(t)), 0.0, 2.0, STEPS), color=INK,
               width=EXACT_W)
    rows = [("e^t (solución)", INK)]
    for n in range(ITERATES):
        color = BLUE if n == ITERATES - 1 else MUTE
        PLOT.curve(c, sample(partial(iterate, n), 0.0, 2.0, STEPS), color=color,
                   width=STROKE)
        PLOT.note(c, 2.02, iterate(n, 2.0), f"y{n}", color=color)
    rows.append(("y0 … y3", MUTE))
    rows.append(("y4", BLUE))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
