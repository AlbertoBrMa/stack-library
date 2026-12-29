"""Capítulo 1: tensión al final de un metro de coaxial abierto, línea frente a circuito."""

import math
from typing import Final

from figures.em_model_coax import COAX_VELOCITY_DATASHEET, COAX_Z0_DATASHEET
from figures.em_model_constants import C0
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

RS: Final = 10.0                   # Ω, resistencia interna del generador
LENGTH: Final = 1.0                # m
TD: Final = LENGTH / (COAX_VELOCITY_DATASHEET * C0)
F_MAX: Final = 200e6
QUARTER: Final = 1 / (4 * TD)


def far_end(f: float) -> float:
    bl = 2 * math.pi * f * TD
    return abs(1 / complex(math.cos(bl), RS / COAX_Z0_DATASHEET * math.sin(bl)))


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 270, (0.0, F_MAX), (0.0, 6.0))
    x_ticks = [(f * 1e6, f"{f} MHz") for f in (0, 50, 100, 150, 200)]
    ax.frame(c, x_ticks, ticks(range(7)), "frecuencia", "|V final| / |V generador|")
    ax.function(c, lambda f: 1.0, color=YEL)
    ax.function(c, far_end, steps=1200, color=BLUE)
    ax.label(c, 66e6, 0.55, "teoría de circuitos: 1 siempre", YEL)
    ax.label(c, QUARTER * 1.04, 5.3, "λ/4", BLUE)
    ax.label(c, 3 * QUARTER * 1.01, 5.3, "3λ/4", BLUE)
    ax.label(c, 60e6, 3.6, "línea de transmisión", BLUE)
    return c.render()
