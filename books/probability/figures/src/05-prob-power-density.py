"""Capítulo 5: potencia en 10 Ω con tensión uniforme entre 4,5 y 5,5 V (cambio de variable)."""

import math
from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import density_histogram, rng, vline
from figures.style import INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 340.0
SAMPLES: Final = 100_000
LOAD: Final = 10.0
V_LO: Final = 4.5
V_HI: Final = 5.5
SPAN: Final = (2.0, 3.1)
BINS: Final = 44
PLOT: Final = Plot(60.0, 30.0, 510.0, 250.0, SPAN, (0.0, 1.6))
LEGEND_AT: Final = (360.0, 40.0)


def pdf(p: float) -> float:
    v = math.sqrt(p * LOAD)
    if not V_LO <= v <= V_HI:
        return 0.0
    return LOAD / (2 * v * (V_HI - V_LO))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks((2.0, 2.2, 2.4, 2.6, 2.8, 3.0), 1), ticks((0.0, 0.4, 0.8, 1.2, 1.6), 1),
               "potencia en la carga (W)", "densidad (por vatio)")
    gen = rng()
    powers = [gen.uniform(V_LO, V_HI) ** 2 / LOAD for _ in range(SAMPLES)]
    density_histogram(PLOT, c, powers, BINS, count_outside=True)
    lo, hi = V_LO**2 / LOAD, V_HI**2 / LOAD
    PLOT.curve(c, [(lo, 0.0)] + [(p, pdf(p)) for p in (lo + (hi - lo) * k / 200
                                                          for k in range(201))] + [(hi, 0.0)],
               color=INK)
    median = ((V_LO + V_HI) / 2) ** 2 / LOAD
    vline(PLOT, c, median, color=MUTE, dashed=True)
    mean = sum(powers) / SAMPLES
    vline(PLOT, c, mean, color=YEL, dashed=True)
    legend(c, *LEGEND_AT, [("densidad por cambio de variable", INK),
                           (f"mediana, {decimal(median)} W", MUTE),
                           (f"media simulada, {decimal(round(mean, 3))} W", YEL)],
           backdrop=True)
    return c.render()
