"""Capítulo 7: las cotas de Markov y Chebyshev frente a la cola de una exponencial de media 1."""

import math
from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

A_LO, A_HI = 1.0, 10.0
FLOOR, CEIL = -5, 0
STEPS: Final = 300
CHEBYSHEV_START: Final = 2.0      # antes, 1/(a - 1)² pasa de 1 y no dice nada


def log_curve(values: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(a, exponent(p)) for a, p in values]


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(80, 30, 520, 250, (A_LO, A_HI), (FLOOR, CEIL))
    ax.frame(c, ticks(range(1, 11)), decade_ticks(range(FLOOR, CEIL + 1)), "a",
             "probabilidad (escala logarítmica)")
    xs = spaced(A_LO, A_HI, STEPS)
    ax.curve(c, log_curve([(a, steady(math.exp(-a))) for a in xs]), color=INK)
    ax.curve(c, log_curve([(a, 1 / a) for a in xs]), color=BLUE)
    tail = spaced(CHEBYSHEV_START, A_HI, STEPS)
    ax.curve(c, log_curve([(a, 1 / (a - 1) ** 2) for a in tail]), color=YEL, dashed=True)
    legend(c, 110, 210, [
        ("exacta: P(X ≥ a) = e^(−a)", INK),  # noqa: RUF001
        ("Markov: 1/a", BLUE),
        ("Chebyshev: 1/(a − 1)²", YEL),  # noqa: RUF001
    ], backdrop=True)
    return c.render()
