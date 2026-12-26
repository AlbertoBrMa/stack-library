"""Capítulo 9: densidad de la corriente de vuelta en el plano bajo una pista."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

XS = [k / 20 for k in range(-120, 121)]


def density(x: float, h: float) -> float:
    """A/mm en el plano, a x mm del eje, para 1 A en la pista a h mm."""
    return 1 / (math.pi * h) / (1 + (x / h) ** 2)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(90, 40, 460, 270, (-6, 6), (0, 1.7))
    ax.frame(
        c,
        ticks(range(-6, 7, 2)),
        ticks((0, 0.4, 0.8, 1.2, 1.6), 1),
        "distancia al eje de la pista (mm)",
        "densidad de la vuelta (A/mm, con 1 A en la pista)",
        x_grid=True,
    )
    ax.function(c, lambda x: density(x, 0.20), XS, color=BLUE)
    ax.function(c, lambda x: density(x, 1.53), XS, color=YEL)
    ax.label(c, 0.35, 1.45, "cuatro capas: plano a 0,20 mm (pico 1,59)", BLUE)
    ax.label(c, 1.2, 0.27, "dos capas: plano a 1,53 mm (pico 0,21)", YEL)
    return c.render()
