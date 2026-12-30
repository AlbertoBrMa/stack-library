"""Capítulo 21: posiciones de 20.000 caminantes tras 25, 100 y 400 pasos frente a la normal."""

import math
from typing import Final

from figures.calc_func import title
from figures.plot_axes import Plot, spaced, ticks
from figures.prob_plot import normal_pdf, rng
from figures.rel_stats import bars
from figures.style import INK
from figures.svg import Canvas

WALKERS: Final = 20_000
TIMES: Final = (25, 100, 400)
PARITY_STEP: Final = 2        # tras n pasos solo se puede estar en posiciones de la paridad de n
SPAN: Final = (-70.0, 70.0)
LEFT, WIDTH, HEIGHT, GAP = 64.0, 540.0, 110.0, 50.0
Y_TOPS: Final = (0.09, 0.045, 0.0225)
Y_MARKS: Final = ((0.0, 0.04, 0.08), (0.0, 0.02, 0.04), (0.0, 0.01, 0.02))


def positions() -> dict[int, list[int]]:
    """Posición de cada caminante en cada instante, contando unos en los primeros n bits."""
    gen = rng()
    out: dict[int, list[int]] = {n: [] for n in TIMES}
    for _ in range(WALKERS):
        bits = gen.getrandbits(max(TIMES))
        for n in TIMES:
            out[n].append(2 * (bits & ((1 << n) - 1)).bit_count() - n)
    return out


def histogram(ax: Plot, c: Canvas, values: list[int], n: int) -> None:
    """Barras de anchura 2 centradas en las posiciones posibles, con altura en densidad."""
    counts: dict[int, int] = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    lo, hi = (int(v) for v in ax.x_range)
    first = lo + (lo + n) % PARITY_STEP + PARITY_STEP
    centers = range(first, hi - 1, PARITY_STEP)
    edges = [k - 1.0 for k in centers] + [centers[-1] + 1.0]
    heights = [counts.get(k, 0) / (WALKERS * PARITY_STEP) for k in centers]
    bars(c, ax, edges, heights, gap=0.5)


def draw() -> str:
    c = Canvas(640, 3 * HEIGHT + 2 * GAP + 90)
    data = positions()
    for k, (n, y_top, marks) in enumerate(zip(TIMES, Y_TOPS, Y_MARKS, strict=True)):
        top = 34 + k * (HEIGHT + GAP)
        ax = Plot(LEFT, top, WIDTH, HEIGHT, SPAN, (0.0, y_top))
        last = k == len(TIMES) - 1
        ax.frame(c, ticks(range(-60, 61, 20)) if last else [], ticks(marks),
                 "posición" if last else "", "")
        histogram(ax, c, data[n], n)
        sigma = math.sqrt(n)
        ax.curve(c, [(x, normal_pdf(x, sigma=sigma)) for x in spaced(*SPAN, 280)], color=INK)
        title(c, LEFT, top - 16, f"tras {n} pasos: normal de varianza {n}")
    return c.render()
