"""Capítulo 17: los rectángulos de la serie armónica tapan la curva 1/x."""

from typing import Final

from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE
from figures.svg import Canvas

BARS: Final = 7
X_MAX: Final = 8.5


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(70, 40, 530, 250, (0.0, X_MAX), (0.0, 1.1))
    ax.frame(c, ticks(range(0, 9)), ticks((0.0, 0.25, 0.5, 0.75, 1.0)), "x", "y")
    for n in range(1, BARS + 1):
        corners = [ax.px(n, 0), ax.px(n, 1 / n), ax.px(n + 1, 1 / n), ax.px(n + 1, 0)]
        c.polygon(corners, fill=BLUE_BG, stroke=BLUE)
    xs = spaced(0.92, X_MAX, 300)
    ax.function(c, lambda x: 1 / x, xs, color=INK)
    ax.label(c, 2.15, 0.62, "rectángulo de altura 1/n", BLUE)
    ax.label(c, 4.3, 0.36, "y = 1/x", INK)
    ax.note(c, 8.4, 0.95, "H₇ = 1 + 1/2 + … + 1/7 ≈ 2,59", color=BLUE, anchor="end")
    ax.note(c, 8.4, 0.85, "área bajo la curva de 1 a 8: ln 8 ≈ 2,08", color=MUTE, anchor="end")
    return c.render()
