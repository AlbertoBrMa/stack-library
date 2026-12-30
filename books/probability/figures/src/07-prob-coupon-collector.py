"""Capítulo 7: histograma de las ejecuciones necesarias para cubrir 50 casos al azar."""

import math
import random
from fractions import Fraction
from typing import Final

from figures.calc_func import title
from figures.plot_axes import Plot, ticks
from figures.prob_plot import rng, vline
from figures.rel_design import bin_counts, histogram
from figures.style import INK, MUTE
from figures.svg import Canvas

CASES: Final = 50
RUNS: Final = 10_000
LO, HI, BINS = 100.0, 550.0, 45
Y_TOP: Final = 900


def runs_until_covered(n: int, azar: random.Random) -> int:
    """La misma función que `ejecuciones_hasta_cubrir` del capítulo."""
    seen: set[int] = set()
    t = 0
    while len(seen) < n:
        seen.add(azar.randrange(n))
        t += 1
    return t


def exact_mean_sigma(n: int) -> tuple[float, float]:
    """n·Hₙ y la raíz de la suma de las varianzas de los tramos geométricos."""
    mean = n * sum(Fraction(1, k) for k in range(1, n + 1))
    var = sum((1 - Fraction(n - i, n)) / Fraction(n - i, n) ** 2 for i in range(n))
    return float(mean), math.sqrt(var)


def draw() -> str:
    azar = rng()
    sample = [runs_until_covered(CASES, azar) for _ in range(RUNS)]
    mean, sigma = exact_mean_sigma(CASES)
    c = Canvas(640, 320)
    ax = Plot(80, 50, 520, 210, (LO, HI), (0, Y_TOP))
    ax.frame(c, ticks([100, 200, 300, 400, 500]), ticks([0, 300, 600, 900]),
             "ejecuciones hasta cubrir los 50 casos", "simulaciones (de 10.000)")
    histogram(ax, c, bin_counts(sample, LO, HI, BINS), LO, HI)
    vline(ax, c, mean, color=INK, width=1.5)
    for x in (mean - sigma, mean + sigma):
        vline(ax, c, x, color=MUTE, dashed=True)
    ax.label(c, mean, Y_TOP * 0.93, f"E[T] = {round(mean)}")
    ax.label(c, mean + sigma, Y_TOP * 0.8, "E[T] + σ", color=MUTE)  # noqa: RUF001
    ax.label(c, mean - sigma, Y_TOP * 0.8, "E[T] − σ", color=MUTE)  # noqa: RUF001
    title(c, 80, 20, f"El coleccionista de cromos con n = {CASES}")
    return c.render()
