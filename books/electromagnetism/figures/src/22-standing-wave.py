"""Capítulo 22: la onda estacionaria delante de un metal y de un vidrio."""

import cmath
import math

from figures.em_model_waves import fresnel
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, MUTED, YEL
from figures.svg import Canvas

Z_RANGE = (-1.5, 0.0)        # en longitudes de onda
WALL_PX = 26.0
HATCH = 8
N_TEXT_GLASS = 1.5          # el vidrio redondo del texto: Γ = -0,2


def envelope(z: float, gamma: complex) -> float:
    return abs(1 + gamma * cmath.exp(2j * 2 * math.pi * z))


def draw() -> str:
    c = Canvas(640, 330)
    p = Plot(70, 30, 500, 230, Z_RANGE, (0, 2.2))
    p.frame(c, ticks([-1.5, -1.25, -1.0, -0.75, -0.5, -0.25, 0.0], 2),
            ticks([0, 0.5, 1.0, 1.5, 2.0], 1), "distancia a la frontera, z/λ",
            "|E| / |Ei|", tick_gap=18, y_label_at=(-50, -16))
    c.rect(p.right, p.top, WALL_PX, p.height, tone=MUTED, radius=0)
    for k in range(HATCH):
        y = p.top + p.height * k / HATCH
        c.line([(p.right, y + p.height / HATCH), (p.right + WALL_PX, y)], color=MUTE)
    glass = fresnel(1.0, N_TEXT_GLASS, 0.0)[0]
    p.function(c, lambda z: 1.0, color=MUTE, dashed=True)
    p.function(c, lambda z: envelope(z, -1.0), color=BLUE)
    p.function(c, lambda z: envelope(z, glass), color=YEL)
    p.label(c, -1.47, 2.08, "metal, Γ = \u22121", color=BLUE)
    text = f"vidrio, Γ = {decimal(glass.real, 1)}"
    p.label(c, -1.12, 1.36, text, color=YEL)
    return c.render()
