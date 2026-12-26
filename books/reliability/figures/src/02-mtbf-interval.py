"""Capítulo 2: intervalo del 90 % del MTBF, relativo a la estimación puntual, según los fallos."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas


def chi2_cdf_even(x: float, dof: int) -> float:
    term, total = math.exp(-x / 2), 0.0
    for i in range(dof // 2):
        total += term
        term *= (x / 2) / (i + 1)
    return 1 - total


def chi2_inv(p: float, dof: int) -> float:
    lo, hi = 0.0, 1000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if chi2_cdf_even(mid, dof) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def bounds(failures: int) -> tuple[float, float]:
    """Límites del MTBF divididos entre la estimación puntual T/r (T se simplifica)."""
    lower = 2 * failures / chi2_inv(0.95, 2 * failures + 2)
    upper = 2 * failures / chi2_inv(0.05, 2 * failures)
    return lower, upper


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 280, (1, 30), (0.1, 30), x_log=True, y_log=True)
    x_ticks = ticks([1, 2, 3, 5, 10, 20, 30])
    y_ticks = ticks([0.1, 0.2, 0.5, 1, 2, 5, 10, 20])
    ax.frame(c, x_ticks, y_ticks, "fallos observados", "MTBF / estimación puntual", x_grid=True)
    rs = list(range(1, 31))
    ax.curve(c, [(r, bounds(r)[1]) for r in rs], color=BLUE)
    ax.curve(c, [(r, bounds(r)[0]) for r in rs], color=BLUE)
    ax.curve(c, [(1, 1), (30, 1)], color=INK, dashed=True)
    ax.label(c, 3.2, 5.5, "límite superior (90 %)", BLUE)
    ax.label(c, 3.2, 0.34, "límite inferior (90 %)", BLUE)
    ax.label(c, 1.1, 1.25, "estimación puntual", MUTE)
    return c.render()
