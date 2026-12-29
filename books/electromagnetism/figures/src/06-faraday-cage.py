"""Capítulo 6: cilindro conductor en un campo uniforme: las líneas acaban en él y dentro E = 0."""

import math
from typing import Final

from figures.em_electro import MINUS, either, outside
from figures.em_fields import Vec, draw_line, field_line, tag
from figures.plot_axes import Plot
from figures.style import BLUE, BLUE_BG, INK, SMALL_SIZE
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 420.0
PLOT: Final = Plot(10, 10, 580, 400, (-3.0, 3.0), (-2.069, 2.069))
A: Final = 1.0                         # radio del cilindro
SEEDS_Y: Final = [-1.98 + 0.18 * k for k in range(23)]
HIT_TOL: Final = 1.02                  # una línea que acaba a menos de esto del eje, acabó en él
EXIT_R: Final = 1.002 * A             # arranque de las líneas de salida, justo fuera del metal
SIGNS: Final = 9
SIGN_GAP: Final = 0.13


def field(x: float, y: float) -> Vec:
    """Campo de un cilindro conductor de radio A en un campo uniforme E0 = 1 a lo largo de x.

    Potencial V = -x(1 - A²/r²) fuera y 0 dentro (cumple la ecuación de Laplace del capítulo 9).
    """
    r2 = x * x + y * y
    if r2 < A * A:
        return 0.0, 0.0
    a2 = A * A
    ex = 1 + a2 * (x * x - y * y) / (r2 * r2)
    ey = 2 * a2 * x * y / (r2 * r2)
    return ex, ey


def in_cylinder(x: float, y: float) -> bool:
    return math.hypot(x, y) < A


def trace(start: Vec) -> list[Vec]:
    return field_line(field, start, step=0.02, steps=600, stop=either(outside(PLOT), in_cylinder))


def draw_signs(c: Canvas) -> None:
    for k in range(SIGNS):
        angle = math.pi / 2 - math.pi * (k + 0.5) / SIGNS
        for side, sign in ((1, "+"), (-1, MINUS)):
            x = side * (A - SIGN_GAP) * math.cos(angle)
            y = (A - SIGN_GAP) * math.sin(angle)
            c.text(*PLOT.px(x, y), sign, TextStyle(size=SMALL_SIZE, color=INK))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    scale = PLOT.width / (PLOT.x_range[1] - PLOT.x_range[0])
    c.circle(*PLOT.px(0, 0), A * scale, fill=BLUE_BG, stroke=BLUE)
    for y0 in SEEDS_Y:
        line = trace((PLOT.x_range[0], y0))
        draw_line(c, PLOT, line, arrow_at=0.25)
        end = line[-1]
        if math.hypot(*end) < HIT_TOL:
            # Por simetría, la línea que acaba a la izquierda vuelve a salir por el punto opuesto.
            r = math.hypot(*end)
            exit_line = trace((-end[0] * EXIT_R / r, end[1] * EXIT_R / r))
            draw_line(c, PLOT, exit_line, arrow_at=0.6)
    draw_signs(c)
    tag(c, PLOT, 0.0, 0.0, "E = 0")
    return c.render()
