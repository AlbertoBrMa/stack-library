"""Capítulo 1: respuesta al escalón del RC, exacta y con la recursión de Euler (a = 0,1 y 0,5)."""

import itertools
import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas


def euler(a: float, steps: int) -> list[tuple[float, float]]:
    y, points = 0.0, [(0.0, 0.0)]
    for n in range(steps):
        y = (1 - a) * y + a
        points.append(((n + 1) * a, y))
    return points


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 520, 240, (0, 5), (0, 1.1))
    ax.frame(c, ticks([0, 1, 2, 3, 4, 5]), [*ticks([0, 0.2, 0.4, 0.8, 1.0]), (0.632, "0,632")],
             "tiempo en constantes de tiempo, t/τ", "salida del RC (V) para un escalón de 1 V")
    ax.function(c, lambda t: 1 - math.exp(-t), color=INK)
    for a, color in ((0.1, BLUE), (0.5, YEL)):
        pts = euler(a, int(5 / a))
        stairs: list[tuple[float, float]] = []
        for (t0, y0), (t1, _) in itertools.pairwise(pts):
            stairs += [(t0, y0), (t1, y0)]
        ax.curve(c, stairs, color=color)
        for t, y in pts:
            c.circle(*ax.px(t, y), 2.5, fill=color)
    ax.label(c, 2.2, 0.72, "exacta: 1 \N{MINUS SIGN} e^(\N{MINUS SIGN}t/τ)", INK)
    ax.label(c, 0.15, 0.95, "Euler, a = 0,1", BLUE)
    ax.label(c, 1.05, 0.45, "Euler, a = 0,5", YEL)
    return c.render()
