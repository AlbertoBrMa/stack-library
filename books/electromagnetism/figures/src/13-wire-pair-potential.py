"""Capítulo 13: curvas de Az constante (líneas de B) de dos hilos con corrientes opuestas."""

import math

from figures.em_fields import Grid, contour, current_mark, draw_contour, join, tag
from figures.em_model_magneto import OnWireError, wire_pair_potential
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE
from figures.svg import Canvas

GAP = 1.0
SPAN_X = 2.0
SPAN_Y = 1.4
LEVELS = [k * 0.08e-6 for k in range(-5, 6)]
GRID = Grid(-SPAN_X, SPAN_X, -SPAN_Y, SPAN_Y, 161, 113)
MARK_R = 7.0
ARROW_PX = 9.0
MIN_POINTS = 2              # una isolínea de dos puntos no tiene tramo donde poner la flecha


def potential(x: float, y: float) -> float:
    try:
        return wire_pair_potential(1.0, GAP, x, y)
    except OnWireError:
        return math.nan


def b_field(x: float, y: float, h: float = 1e-6) -> tuple[float, float]:
    return ((potential(x, y + h) - potential(x, y - h)) / (2 * h),
            -(potential(x + h, y) - potential(x - h, y)) / (2 * h))


def direction_arrow(c: Canvas, plot: Plot, line: list[tuple[float, float]]) -> None:
    x, y = max(line, key=lambda p: p[1])
    bx, by = b_field(x, y)
    size = math.hypot(bx, by)
    if size == 0:
        return
    px, py = plot.px(x, y)
    ux, uy = bx / size, -by / size
    c.arrow([(px - ux * ARROW_PX, py - uy * ARROW_PX), (px + ux * ARROW_PX, py + uy * ARROW_PX)],
            color=BLUE)


def draw() -> str:
    c = Canvas(560, 400)
    plot = Plot(20, 20, 520, 364, (-SPAN_X, SPAN_X), (-SPAN_Y, SPAN_Y))
    for level in LEVELS:
        segments = contour(potential, GRID, level)
        draw_contour(c, plot, segments, color=BLUE if level else MUTE, dashed=level == 0)
        for line in join(segments):
            if level and len(line) > MIN_POINTS:
                direction_arrow(c, plot, line)
    current_mark(c, *plot.px(-GAP / 2, 0.0), into=False, r=MARK_R)
    current_mark(c, *plot.px(GAP / 2, 0.0), into=True, r=MARK_R)
    tag(c, plot, 0.3, -SPAN_Y + 0.1, "Az = 0", MUTE)
    return c.render()
