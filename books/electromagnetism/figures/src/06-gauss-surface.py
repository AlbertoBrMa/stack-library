"""Capítulo 6: una superficie cerrada irregular, una carga dentro y otra fuera."""

import itertools
import math
from typing import Final

from figures.em_electro import Seeds, Tracing, either, near, outside, seeded_lines
from figures.em_fields import Vec, charge, draw_line, tag
from figures.em_model_electro import Charge, point_field
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

WIDTH: Final = 620.0
HEIGHT: Final = 380.0
PLOT: Final = Plot(10, 10, 600, 340, (-2.2, 4.0), (-1.75, 1.75))
INSIDE: Final = Charge(0.5e-9, 0.0, 0.0)
OUTSIDE: Final = Charge(2e-9, 2.4, 0.3)
LINES: Final = 10
SEED_R: Final = 0.08
CROSS_R: Final = 4.0
SHAPE: Final = 300                       # puntos del contorno de la superficie


def surface_radius(theta: float) -> float:
    """Radio de la «patata» en la dirección theta, alrededor de la carga de dentro."""
    return 1.15 + 0.22 * math.cos(3 * theta) + 0.12 * math.sin(2 * theta + 0.6)


def inside(p: Vec) -> bool:
    return math.hypot(*p) < surface_radius(math.atan2(p[1], p[0]))


def crossings(line: list[Vec]) -> list[Vec]:
    return [b for a, b in itertools.pairwise(line) if inside(a) != inside(b)]


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    field = point_field([INSIDE, OUTSIDE])
    stop = either(outside(PLOT), near([(INSIDE.x, INSIDE.y), (OUTSIDE.x, OUTSIDE.y)], 0.05))
    tracing = Tracing(step=0.02, steps=500)
    contour = [surface_radius(2 * math.pi * k / SHAPE) for k in range(SHAPE + 1)]
    pts = [PLOT.px(r * math.cos(2 * math.pi * k / SHAPE), r * math.sin(2 * math.pi * k / SHAPE))
           for k, r in enumerate(contour)]
    c.polygon(pts, fill="none", stroke=BLUE)
    c.line(pts, color=BLUE, width=2.5)
    for ch, color, count in ((INSIDE, INK, LINES), (OUTSIDE, YEL, 3 * LINES)):
        seeds = Seeds(ch.x, ch.y, SEED_R, count, phase=math.pi / count)
        for line in seeded_lines(field, seeds, tracing, stop):
            draw_line(c, PLOT, line, color=color, arrow_at=0.7)
            if ch is OUTSIDE:
                for p in crossings(line):
                    c.circle(*PLOT.px(*p), CROSS_R, fill=YEL_BG, stroke=YEL)
    charge(c, PLOT, INSIDE.x, INSIDE.y, positive=True)
    charge(c, PLOT, OUTSIDE.x, OUTSIDE.y, positive=True)
    tag(c, PLOT, INSIDE.x + 0.25, INSIDE.y - 0.3, "q1")
    tag(c, PLOT, OUTSIDE.x + 0.25, OUTSIDE.y - 0.3, "q2")
    c.text(WIDTH / 2, HEIGHT - 14,
           "flujo que sale de la superficie azul = q1/ε0;"
           " cada línea de q2 que entra vuelve a salir",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
