"""Capítulo 13: escalón del RC de 1,55 ms discretizado con Ts = 4 ms: exacto, Tustin y Euler."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_discrete import signed_stems
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

TAU = 1.549e-3
TS = 4e-3
STEPS = 6


def step(pole: float, gain_now: float, gain_prev: float) -> list[float]:
    """y[n] = pole·y[n-1] + gain_now·x[n] + gain_prev·x[n-1], con x un escalón unidad."""
    out, y, x1 = [], 0.0, 0.0
    for _ in range(STEPS):
        y = pole * y + gain_now + gain_prev * x1
        x1 = 1.0
        out.append(y)
    return out


def draw() -> str:
    exact = math.exp(-TS / TAU)
    forward = 1 - TS / TAU
    k = TS / (2 * TAU)
    tustin = (1 - k) / (1 + k)
    c = Canvas(640, 360)
    ax = Plot(70, 40, 540, 250, (-0.3, STEPS - 0.5), (-6.5, 11.5))
    ax.frame(c, ticks(range(STEPS)), ticks([-5, 0, 1, 5, 10]), "muestra n", "salida")
    ax.curve(c, list(enumerate(step(exact, 0, 1 - exact))), color=BLUE)
    signed_stems(ax, c, list(enumerate(step(exact, 0, 1 - exact))), color=BLUE)
    ax.curve(c, list(enumerate(step(tustin, k / (1 + k), k / (1 + k)))), color=INK, dashed=True)
    ax.curve(c, list(enumerate(step(forward, 0, TS / TAU))), color=YEL)
    ax.label(c, 3.6, 2.4, "exacto", BLUE)
    ax.label(c, 1.6, 2.2, "Tustin", INK)
    ax.label(c, 2.2, 8.5, "Euler hacia delante", YEL)
    return c.render()
