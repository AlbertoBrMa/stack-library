"""Capítulo 3: respuesta al escalón y al impulso del RC de referencia (τ = 100 microsegundos)."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

TAU = 100.0  # microsegundos


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0, 500), (0, 1.0))
    y_ticks = ticks([0, 0.25, 0.5, 0.632, 0.75, 1], 3)
    ax.frame(c, ticks(range(0, 501, 100), unit="\N{MICRO SIGN}s"), y_ticks, "tiempo", "")
    ax.curve(c, [(TAU, 0), (TAU, 1)], color=MUTE, dashed=True)
    ax.function(c, lambda t: 1 - math.exp(-t / TAU), color=BLUE)
    ax.function(c, lambda t: math.exp(-t / TAU), color=YEL)
    ax.label(c, 230, 0.86, "escalón: s(t) = 1 \N{MINUS SIGN} e^(\N{MINUS SIGN}t/τ)", BLUE)
    ax.label(c, 170, 0.26, "impulso: τ·h(t) = e^(\N{MINUS SIGN}t/τ)", YEL)
    ax.note(c, 104, 0.05, "t = τ = 100 \N{MICRO SIGN}s", color=MUTE)
    ax.label(c, 230, 0.55, "h(t) es la pendiente de s(t)", MUTE)
    return c.render()
