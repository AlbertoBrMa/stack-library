"""Capítulo 11: equipotenciales y líneas de corriente en una pista de cobre en L."""

import math

from figures.em_fields import Grid, ScalarField, draw_line, field_line
from figures.em_laplace import equipotentials
from figures.em_model_laplace_net import BEND_ARM, BEND_WIDTH, bend
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, STROKE, WARM
from figures.svg import Canvas, TextStyle

PLOT = Plot(60, 40, 340, 340, (0.0, BEND_ARM), (0.0, BEND_ARM))
INNER = BEND_ARM - BEND_WIDTH            # la esquina interior está en (INNER, BEND_WIDTH)
LEVELS = tuple(k / 20 for k in range(1, 20))
LINES = 5
SEEDS = tuple(BEND_WIDTH * (k + 0.5) / LINES for k in range(LINES))
STEP, STEPS = 0.2, 2000
EDGE = 1e-9
HOT_R = 4.0
SOR_SWEEPS = 398            # las que pide hoy la tolerancia por defecto (1e-6), fijas
CONTOUR_GRID = Grid(0.0, BEND_ARM, 0.0, BEND_ARM, BEND_ARM + 1, BEND_ARM + 1)


def in_hole(x: float, y: float) -> bool:
    return x < INNER - EDGE and y > BEND_WIDTH + EDGE


def stop(x: float, y: float) -> bool:
    return in_hole(x, y) or not (0 <= x <= BEND_ARM and 0 <= y < BEND_ARM)


def masked(potential: ScalarField) -> ScalarField:
    return lambda x, y: math.nan if in_hole(x, y) else potential(x, y)


def copper(c: Canvas) -> None:
    outline = [(0, 0), (BEND_ARM, 0), (BEND_ARM, BEND_ARM), (INNER, BEND_ARM),
               (INNER, BEND_WIDTH), (0, BEND_WIDTH)]
    c.polygon([PLOT.px(x, y) for x, y in outline], fill=WARM.fill, stroke=INK)


def labels(c: Canvas) -> None:
    style = TextStyle(anchor="start", size=SMALL_SIZE)
    c.text(PLOT.left - 8, PLOT.y(BEND_WIDTH / 2), "entra I", TextStyle(anchor="end",
           size=SMALL_SIZE, color=BLUE))
    c.text(PLOT.x(BEND_ARM - BEND_WIDTH / 2), PLOT.top - 14, "sale I",
           TextStyle(size=SMALL_SIZE, color=BLUE))
    hot_x, hot_y = PLOT.px(INNER, BEND_WIDTH)
    c.circle(hot_x, hot_y, HOT_R, fill=INK)
    c.text(hot_x - 10, hot_y - 16, "esquina interior: la más caliente",
           TextStyle(anchor="end", size=SMALL_SIZE))
    dead_x, dead_y = PLOT.px(BEND_ARM, 0)
    c.text(dead_x + 8, dead_y + 14, "esquina exterior: zona muerta", style)
    c.text(PLOT.left, PLOT.bottom + 34, "equipotenciales cada 0,05 V (gris); corriente (azul)",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(600, 430)
    sol, _ = bend(sweeps=SOR_SWEEPS)
    copper(c)
    equipotentials(c, PLOT, masked(sol.at), CONTOUR_GRID, LEVELS)
    for y in SEEDS:
        line = field_line(sol.field, (EDGE, y), step=STEP, steps=STEPS, stop=stop)
        draw_line(c, PLOT, line, color=BLUE, arrow_at=0.25)
    c.line([PLOT.px(0, 0), PLOT.px(0, BEND_WIDTH)], color=BLUE, width=STROKE * 2)
    c.line([PLOT.px(INNER, BEND_ARM), PLOT.px(BEND_ARM, BEND_ARM)], color=BLUE, width=STROKE * 2)
    labels(c)
    return c.render()
