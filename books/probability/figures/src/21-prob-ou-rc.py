"""Capítulo 21: el ruido de un RC de 10 kΩ y 1 pF (Ornstein-Uhlenbeck) y su histograma."""

import math
from typing import Final

from figures.em_model_constants import K_BOLTZMANN
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.prob_plot import indexed, normal_pdf, rng
from figures.prob_proc_model import ou_exact
from figures.prob_proc_plot import bands, side_histogram
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

TEMPERATURE: Final = 300.0
RESISTANCE: Final = 10e3
CAPACITANCE: Final = 1e-12
STEPS_PER_TAU: Final = 10
TAUS_SHOWN: Final = 100
LONG_RUN: Final = 100_000
MICRO: Final = 1e6
NANO: Final = 1e9
TAU_NS: Final = RESISTANCE * CAPACITANCE * NANO
SIGMA_UV: Final = math.sqrt(K_BOLTZMANN * TEMPERATURE / CAPACITANCE) * MICRO
SPAN: Final = (-220.0, 220.0)
MAIN: Final = Plot(64.0, 34.0, 420.0, 280.0, (0.0, TAUS_SHOWN * TAU_NS), SPAN)
SIDE: Final = Plot(522.0, 34.0, 100.0, 280.0, (0.0, 0.009), SPAN)


def runs() -> tuple[list[list[float]], list[float]]:
    """Tres trayectorias de 100 constantes de tiempo y una larga, en microvoltios."""
    gen = rng()
    a = steady(math.exp(-1 / STEPS_PER_TAU))
    shown = [ou_exact(TAUS_SHOWN * STEPS_PER_TAU, a, SIGMA_UV, gen) for _ in range(3)]
    return shown, ou_exact(LONG_RUN, a, SIGMA_UV, gen)


def draw() -> str:
    c = Canvas(640, 380)
    shown, long_run = runs()
    bands(c, MAIN, SIGMA_UV, 3 * SIGMA_UV)
    MAIN.frame(c, ticks(range(0, 1001, 200)), ticks([-200, -100, 0, 100, 200]), "t (ns)",
               "tensión en C (\N{MICRO SIGN}V)")
    dt = TAU_NS / STEPS_PER_TAU
    for run, color in zip(shown, (BLUE, YEL, MUTE), strict=True):
        MAIN.curve(c, indexed(run, step=dt), color=color, width=THIN)
    SIDE.frame(c, [], [], "densidad", "")
    side_histogram(SIDE, c, long_run, 44)
    pdf = [(normal_pdf(v, sigma=SIGMA_UV), v) for v in spaced(*SPAN, 160)]
    SIDE.curve(c, pdf, color=INK)
    return c.render()
