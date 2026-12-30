"""Capítulo 21: autovalores del sistema de 19 nodos frente a los de la aleta continua."""

import math
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.ode_pde_model import ALPHA, LENGTH
from figures.ode_pde_numeric import eigenvalue
from figures.ode_plot import steady
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 320.0
NODES: Final = 19
PLOT: Final = Plot(60.0, 28.0, 470.0, 230.0, (0.0, NODES + 1), (0.0, 30.0))
LEGEND_AT: Final = (90.0, 50.0)
ALPHA_SIGN: Final = "\N{GREEK SMALL LETTER ALPHA}"


def _continuous(k: int) -> float:
    return steady(ALPHA * (k * math.pi / LENGTH) ** 2)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, NODES + 2, 5)), ticks(range(0, 31, 5)), "modo k",
               "\N{MINUS SIGN}λ_k (1/s)")
    ks = range(1, NODES + 1)
    PLOT.curve(c, [(k, _continuous(k)) for k in ks], color=INK)
    dots(PLOT, c, [(k, steady(-eigenvalue(k, NODES))) for k in ks], color=BLUE)
    legend(c, *LEGEND_AT, [(f"aleta continua: {ALPHA_SIGN}·(kπ/L)²", INK),
                           (f"19 nodos: (4{ALPHA_SIGN}/Δx²)·sin²(kπ/40)", BLUE)], backdrop=True)
    return c.render()
