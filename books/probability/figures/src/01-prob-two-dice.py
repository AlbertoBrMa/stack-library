"""Capítulo 1: suma de dos dados, frecuencias de 36.000 tiradas frente a las exactas."""

from collections import Counter
from fractions import Fraction
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import grouped, legend
from figures.plot_axes import Plot, ticks
from figures.prob_plot import pmf, rng
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 340.0
ROLLS: Final = 36_000
FACES: Final = 6
SUMS: Final = range(2, 2 * FACES + 1)
PLOT: Final = Plot(60.0, 30.0, 510.0, 250.0, (1.0, 13.0), (0.0, 0.18))
LEGEND_AT: Final = (390.0, 40.0)


def exact(total: int) -> Fraction:
    ways = sum(1 for a in range(1, FACES + 1) if 1 <= total - a <= FACES)
    return Fraction(ways, FACES * FACES)


def simulated() -> Counter[int]:
    gen = rng()
    return Counter(gen.randint(1, FACES) + gen.randint(1, FACES) for _ in range(ROLLS))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(SUMS), ticks((0.0, 0.05, 0.1, 0.15), 2),
               "suma de los dos dados", "probabilidad")
    uniform = 1 / len(SUMS)
    PLOT.curve(c, [(1.0, uniform), (13.0, uniform)], color=YEL, dashed=True)
    counts = simulated()
    pmf(c, PLOT, [(s, counts[s] / ROLLS) for s in SUMS], color=BLUE)
    dots(PLOT, c, [(float(s), float(exact(s))) for s in SUMS], color=INK)
    legend(c, *LEGEND_AT, [(f"{grouped(ROLLS)} tiradas simuladas", BLUE),
                           ("probabilidad exacta", INK),
                           (f"1/{len(SUMS)} (once valores iguales)", YEL)], backdrop=True)
    return c.render()
