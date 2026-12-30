"""Capítulo 21: 30 paseos aleatorios de 1000 pasos con las envolventes de una y dos raíces de n."""

import math
from typing import Final

from figures.plot_axes import Plot, spaced, ticks
from figures.prob_plot import rng
from figures.prob_proc_model import bit_walk
from figures.prob_proc_plot import collinear_free
from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas

WALKS: Final = 30
STEPS: Final = 1000
EVERY: Final = 4              # se dibuja una posición de cada cuatro
LABEL_AT: Final = 930.0
PLOT: Final = Plot(64.0, 30.0, 540.0, 320.0, (0.0, float(STEPS)), (-100.0, 100.0))


def walks() -> list[list[int]]:
    gen = rng()
    return [bit_walk(STEPS, gen) for _ in range(WALKS)]


def sampled(path: list[int]) -> list[tuple[float, float]]:
    """Una posición de cada EVERY, sin los vértices de los tramos rectos."""
    return collinear_free([(float(n), float(s)) for n, s in enumerate(path)][::EVERY])


def draw() -> str:
    c = Canvas(640, 410)
    PLOT.frame(c, ticks(range(0, STEPS + 1, 200)), ticks(range(-100, 101, 50)), "paso n",
               "posición")
    paths = walks()
    for path in paths[1:]:
        PLOT.curve(c, sampled(path), color=MUTE, width=THIN)
    PLOT.curve(c, sampled(paths[0]), color=BLUE)
    envelope = spaced(0.0, float(STEPS), 200)
    for scale in (1, 2):
        for sign in (1, -1):
            PLOT.curve(c, [(n, sign * scale * math.sqrt(n)) for n in envelope], color=INK,
                       dashed=True)
    PLOT.label(c, LABEL_AT, 2 * math.sqrt(LABEL_AT), "2√n")
    PLOT.label(c, LABEL_AT, math.sqrt(LABEL_AT), "√n")
    return c.render()
