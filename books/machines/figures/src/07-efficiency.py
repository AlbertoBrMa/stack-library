"""Capítulo 7: rendimiento del transformador de 400 kVA frente al índice de carga."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

S_N, P0, PK = 400e3, 387.0, 3250.0


def efficiency(x: float, fp: float) -> float:
    p = x * S_N * fp
    return 100 * p / (p + P0 + x**2 * PK)


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 500, 250, (0, 1.2), (98.0, 99.6))
    ax.frame(c, ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2], 1),
             ticks([98.0, 98.4, 98.8, 99.2, 99.6], 1, "%"), "índice de carga x",
             "rendimiento", x_grid=True)
    xs = [0.065 + k * 0.005 for k in range(228)]
    ax.function(c, lambda x: efficiency(x, 1.0), xs, color=BLUE)
    ax.function(c, lambda x: efficiency(x, 0.8), xs, color=YEL)
    x_opt = math.sqrt(P0 / PK)
    c.circle(*ax.px(x_opt, efficiency(x_opt, 1.0)), 4, fill=BLUE)
    ax.label(c, x_opt - 0.03, 99.53, "máximo: 99,44 % en x = 0,345", BLUE)
    ax.label(c, 0.86, 99.33, "cos φ = 1", BLUE)
    ax.label(c, 0.82, 98.78, "cos φ = 0,8", YEL)
    return c.render()
