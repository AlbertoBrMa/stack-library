"""Capítulo 9: la latencia total de tres servicios en serie y tres maneras de dar su p99."""

import math
from statistics import NormalDist
from typing import Final

from figures.ode_plot import steady
from figures.plot_axes import Plot, ticks
from figures.prob_limit_model import SERVICES, chain_totals
from figures.prob_plot import density_histogram, vline
from figures.style import INK, MUTE, YEL
from figures.svg import Canvas

N: Final = 100_000
SEED: Final = 2026
LO, HI, BINS = 0.0, 220.0, 110
Y_TOP: Final = 0.022
P99: Final = 0.99
YELLOW_SHIFT: Final = -42.0    # ms: el rótulo de la última línea va a su izquierda


def draw() -> str:
    totals = sorted(chain_totals(N, SEED))
    z = NormalDist().inv_cdf(P99)
    mean = sum(m * steady(math.exp(s * s / 2)) for m, s in SERVICES)
    var = sum((m * steady(math.exp(s * s / 2))) ** 2 * (steady(math.exp(s * s)) - 1)
              for m, s in SERVICES)
    normal = steady(mean + z * math.sqrt(var))
    real = totals[int(P99 * N)]
    summed = sum(m * steady(math.exp(z * s)) for m, s in SERVICES)
    marks = [
        (normal, MUTE, True, f"normal: {round(normal)} ms", 0.0),
        (real, INK, False, f"real: {round(real)} ms", 0.0),
        (summed, YEL, False, f"Σ p99: {round(summed)} ms", YELLOW_SHIFT),
    ]
    c = Canvas(640, 340)
    ax = Plot(80, 40, 520, 220, (LO, HI), (0, Y_TOP))
    ax.frame(c, ticks([0, 50, 100, 150, 200]), ticks([0, 0.01, 0.02], 2),
             "latencia total (ms)", "densidad (1/ms)")
    density_histogram(ax, c, totals, BINS, count_outside=True)
    for k, (x, color, dashed, text, shift) in enumerate(marks):
        vline(ax, c, x, color=color, dashed=dashed, width=2)
        ax.label(c, x + shift, Y_TOP * (0.9 - 0.12 * k), text, color=color)
    return c.render()
