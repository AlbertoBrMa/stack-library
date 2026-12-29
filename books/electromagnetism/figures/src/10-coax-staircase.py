"""Capítulo 10: un cuarto del coaxial de referencia en una rejilla cuadrada de 12 x 12."""

import math

from figures.em_model_coax import COAX_A, COAX_B
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, STROKE, THIN
from figures.svg import Canvas, TextStyle

INTERVALS = 12
PLOT = Plot(60, 30, 340, 340, (0.0, COAX_B), (0.0, COAX_B))
FIXED_R = 4.5
FREE_R = 2.0
ARC_STEPS = 60
NOTE = ("La escalera encoge el vivo", "y agranda la malla:", "la capacidad sale por debajo.")


def coords() -> list[float]:
    return [COAX_B * k / INTERVALS for k in range(INTERVALS + 1)]


def arc(c: Canvas, r: float, color: str) -> None:
    turn = math.pi / 2
    points = [PLOT.px(r * math.cos(turn * k / ARC_STEPS), r * math.sin(turn * k / ARC_STEPS))
              for k in range(ARC_STEPS + 1)]
    c.line(points, color=color, width=STROKE * 2)


def nodes(c: Canvas) -> None:
    xs = coords()
    for x in xs:
        c.line([PLOT.px(x, 0), PLOT.px(x, COAX_B)], color=MUTE, width=THIN / 2)
        c.line([PLOT.px(0, x), PLOT.px(COAX_B, x)], color=MUTE, width=THIN / 2)
    for x in xs:
        for y in xs:
            r = math.hypot(x, y)
            if r <= COAX_A:
                c.circle(*PLOT.px(x, y), FIXED_R, fill=BLUE, stroke=BLUE)
            elif r >= COAX_B:
                c.circle(*PLOT.px(x, y), FIXED_R, fill=MUTE, stroke=MUTE)
            else:
                c.circle(*PLOT.px(x, y), FREE_R, fill=INK)


def labels(c: Canvas) -> None:
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    c.text(PLOT.x(COAX_B / 2), PLOT.bottom + 18, "eje x: simetría, borde libre", small)
    c.text(PLOT.left - 18, PLOT.y(COAX_B / 2), "eje y: simetría, borde libre", small, rotate=-90)
    angle = math.radians(35)
    PLOT.label(c, COAX_A * math.cos(angle), COAX_A * math.sin(angle), "vivo, radio a",
               color=BLUE)
    PLOT.label(c, COAX_B * 0.42, COAX_B * 0.8, "malla, radio b", color=INK)
    x = PLOT.right + 20
    for k, line in enumerate(NOTE):
        c.text(x, PLOT.top + 120 + 18 * k, line, TextStyle(anchor="start", size=SMALL_SIZE))


def draw() -> str:
    c = Canvas(600, 410)
    nodes(c)
    arc(c, COAX_A, BLUE)
    arc(c, COAX_B, INK)
    labels(c)
    return c.render()

