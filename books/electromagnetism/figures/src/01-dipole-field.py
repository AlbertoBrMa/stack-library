"""Capítulo 1: el campo de un dipolo, como rejilla de flechas y como líneas de campo."""

import math
from typing import Final

from figures.em_fields import Grid, arrow_grid, charge, draw_line, field_line, tag
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 330.0
SPAN_X: Final = (-3.0, 3.0)
SPAN_Y: Final = (-1.65, 1.65)
D: Final = 1.0                     # semiseparación de las cargas
SEEDS: Final = 12                  # líneas que salen de la carga positiva
SEED_R: Final = 0.12
STOP_R: Final = 0.1
STEP: Final = 0.02
STEPS: Final = 800
ARROWS: Final = Grid(-2.75, 2.75, -1.4, 1.4, 12, 7)


def dipole(x: float, y: float) -> tuple[float, float]:
    ex = ey = 0.0
    for q, cx in ((1.0, -D), (-1.0, D)):
        dx, dy = x - cx, y
        r3 = math.hypot(dx, dy) ** 3
        if r3 == 0:
            return 0.0, 0.0
        ex += q * dx / r3
        ey += q * dy / r3
    return ex, ey


def stop(x: float, y: float) -> bool:
    outside = not (SPAN_X[0] < x < SPAN_X[1] and SPAN_Y[0] < y < SPAN_Y[1])
    return outside or math.hypot(x - D, y) < STOP_R


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    plot = Plot(0, 0, WIDTH, HEIGHT, SPAN_X, SPAN_Y)
    arrow_grid(c, plot, dipole, ARROWS, color=BLUE)
    for k in range(SEEDS):
        a = 2 * math.pi * (k + 0.5) / SEEDS
        start = (-D + SEED_R * math.cos(a), SEED_R * math.sin(a))
        line = field_line(dipole, start, step=STEP, steps=STEPS, stop=stop)
        draw_line(c, plot, line, color=MUTE, arrow_at=0.3)
    charge(c, plot, -D, 0.0, positive=True)
    charge(c, plot, D, 0.0, positive=False)
    tag(c, plot, -D, -0.35, "+q", INK)
    tag(c, plot, D, -0.35, "\N{MINUS SIGN}q", INK)
    return c.render()
