"""Capítulo 17: el mismo ruido blanco, filtrado por un AR(1) con a = 0,9 y acumulado en un paseo."""

import math
from typing import Final

from figures.calc_func import title
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.prob_plot import indexed, rng
from figures.prob_proc_model import AR_COEF, walk, white
from figures.style import BLUE, MUTE, THIN
from figures.svg import Canvas

SAMPLES: Final = 300
LEFT, WIDTH, HEIGHT, GAP = 60.0, 540.0, 120.0, 52.0
PANELS: Final = (
    ("ruido blanco, \N{GREEK SMALL LETTER SIGMA} = 1", (-4.0, 4.0), (-3, 0, 3)),
    (f"AR(1) con a = {decimal(AR_COEF)}", (-8.0, 8.0), (-6, 0, 6)),
    ("paseo aleatorio", (-30.0, 30.0), (-20, 0, 20)),
)


def series() -> list[list[float]]:
    noise = white(SAMPLES, rng())
    filtered, x = [], 0.0
    for w in noise:
        x = AR_COEF * x + w
        filtered.append(x)
    return [noise, filtered, walk(noise)]


def draw() -> str:
    c = Canvas(640, 3 * HEIGHT + 2 * GAP + 80)
    for k, ((name, span, marks), values) in enumerate(zip(PANELS, series(), strict=True)):
        top = 34 + k * (HEIGHT + GAP)
        ax = Plot(LEFT, top, WIDTH, HEIGHT, (0.0, float(SAMPLES)), span)
        last = k == len(PANELS) - 1
        ax.frame(c, ticks(range(0, SAMPLES + 1, 50)) if last else [], ticks(marks),
                 "muestra n" if last else "", "")
        if last:
            envelope = spaced(0.0, float(SAMPLES), 150)
            for sign in (1, -1):
                ax.curve(c, [(n, sign * math.sqrt(n)) for n in envelope], color=MUTE,
                         dashed=True, width=THIN)
        ax.curve(c, indexed(values), color=BLUE)
        title(c, LEFT, top - 14, name)
    return c.render()
