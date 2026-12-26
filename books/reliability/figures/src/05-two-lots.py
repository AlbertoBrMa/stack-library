"""Capítulo 5: los dos lotes de fuentes en papel de Weibull, con sus rectas y su B10."""

import math

from figures.plot_axes import ticks
from figures.rel_stats import WeibullPaper, censored_sample, johnson_ranks, weibull_mle, weibull_y
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

LOTS = (("lote A (actual)", censored_sample(40, 3.0, 2500, 2000, seed=11), BLUE),
        ("lote B (nuevo)", censored_sample(40, 3.0, 1800, 2000, seed=12), YEL))


def draw() -> str:
    c = Canvas(640, 420)
    paper = WeibullPaper(90, 40, 500, 300, (200, 10_000), (0.01, 0.99))
    t_ticks = ticks([200, 500, 1000, 2000, 5000, 10_000], unit="h")
    paper.frame(c, t_ticks, "horas de ensayo", percents=(1, 2, 5, 10, 20, 40, 63.2, 90, 99))
    ax = paper.plot
    y10 = weibull_y(0.10)
    c.line([ax.px(200, y10), ax.px(10_000, y10)], color=MUTE, dashed=True)
    for k, (name, units, color) in enumerate(LOTS):
        beta, eta = weibull_mle(units)
        paper.line(c, beta, eta, color=color)
        for t, f in johnson_ranks(units):
            paper.point(c, t, f, color=color)
        b10 = eta * (-math.log(0.9)) ** (1 / beta)
        c.circle(*ax.px(b10, y10), 5, fill="none", stroke=color)
        ax.label(c, 210, 1.1 - 0.55 * k, f"{name}: B10 = {b10:.0f} h", color)
    ax.note(c, 9500, y10 + 0.18, "10 % fallados", color=MUTE, anchor="end")
    return c.render()
