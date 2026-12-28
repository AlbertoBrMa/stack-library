"""Capítulo 11: fmm de una bobina concentrada, de un devanado repartido y su fundamental."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

DEGREES = [k * 0.5 for k in range(721)]
SLOTS = (-20.0, 0.0, 20.0)   # q = 3 bobinas por polo y fase, separadas 20°


def square(theta: float, shift: float = 0.0) -> float:
    return 0.5 if math.cos(math.radians(theta - shift)) >= 0 else -0.5


def distributed(theta: float) -> float:
    return sum(square(theta, s) for s in SLOTS) / len(SLOTS)


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(80, 40, 520, 230, (0, 360), (-0.8, 0.8))
    ax.frame(c, [(v, f"{v}°") for v in range(0, 361, 90)], ticks([-0.6, -0.3, 0, 0.3, 0.6], 1),
             "ángulo en el entrehierro, θ (eléctrico)", "fmm (en múltiplos de N·i)", x_grid=True)
    ax.curve(c, [(d, square(d)) for d in DEGREES], color=MUTE, dashed=True)
    ax.curve(c, [(d, distributed(d)) for d in DEGREES], color=BLUE)
    ax.function(c, lambda d: 2 / math.pi * math.cos(math.radians(d)), color=YEL)
    ax.label(c, 185, 0.66, "una bobina (cuadrada)", MUTE)
    ax.label(c, 196, -0.66, "repartida, q = 3", BLUE)
    ax.label(c, 120, 0.3, "fundamental: 0,637", YEL)
    return c.render()
