"""Capítulo 6: uniformes de PCG32 convertidos en exponenciales (inversa) y normales (Box-Muller)."""

import math
from functools import partial
from typing import Final

from figures.ode_plot import steady
from figures.plot_axes import Plot, ticks
from figures.prob_basic_rng import PCG_BITS, box_muller, pcg32, uniforms
from figures.prob_est_queue_model import LAMBDA
from figures.prob_plot import density_histogram, normal_pdf
from figures.style import INK
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 600.0
SAMPLES: Final = 20_000
RATE: Final = LAMBDA        # peticiones por segundo
MS: Final = 1000.0
TOP: Final = Plot(60.0, 30.0, 510.0, 210.0, (0.0, 60.0), (0.0, 0.09))
BOTTOM: Final = Plot(60.0, 330.0, 510.0, 210.0, (-4.0, 4.0), (0.0, 0.45))


def exponential_pdf(t_ms: float) -> float:
    return steady(RATE / MS * math.exp(-RATE * t_ms / MS))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    u = uniforms(pcg32(2026, 54), SAMPLES, PCG_BITS)
    v = uniforms(pcg32(2027, 54), SAMPLES, PCG_BITS)
    TOP.frame(c, ticks(range(0, 61, 10)), ticks((0.0, 0.02, 0.04, 0.06, 0.08), 2),
              "espera \N{MINUS SIGN}ln(1 \N{MINUS SIGN} u)/80 (ms)", "densidad (por milisegundo)")
    waits = [steady(-math.log(1 - x) / RATE * MS) for x in u]
    density_histogram(TOP, c, waits, 40, count_outside=True)
    TOP.function(c, exponential_pdf, color=INK)
    normals = [z for a, b in zip(u, v, strict=True) for z in box_muller(a, b)]
    BOTTOM.frame(c, ticks(range(-4, 5)), ticks((0.0, 0.1, 0.2, 0.3, 0.4), 1),
                 "normal de Box-Muller", "densidad")
    density_histogram(BOTTOM, c, normals, 40, count_outside=True)
    BOTTOM.function(c, partial(normal_pdf, mu=0.0, sigma=1.0), color=INK)
    return c.render()
