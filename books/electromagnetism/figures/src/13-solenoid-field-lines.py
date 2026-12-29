"""Capítulo 13: líneas de B de un solenoide de longitud cuatro veces su radio, en corte."""

from figures.em_fields import current_mark
from figures.em_magneto import axis, draw_lines
from figures.em_model_magneto import solenoid_field
from figures.plot_axes import Plot
from figures.svg import Canvas

RADIUS = 1.0
LENGTH = 4.0
TURNS = 16
SPAN_X = 4.2
SPAN_Y = 2.6
SEEDS = [(0.0, y) for y in (-0.85, -0.6, -0.3, 0.0, 0.3, 0.6, 0.85)]
STEP = 0.02
STEPS = 1500
MARK_R = 5.0


def field(x: float, y: float) -> tuple[float, float]:
    b_rho, b_z = solenoid_field(RADIUS, LENGTH, TURNS, y, x)
    return b_z, (b_rho if y >= 0 else -b_rho)


def draw() -> str:
    c = Canvas(620, 400)
    plot = Plot(20, 20, 580, 360, (-SPAN_X, SPAN_X), (-SPAN_Y, SPAN_Y))
    axis(c, plot, (-SPAN_X, 0.0), (SPAN_X, 0.0))
    draw_lines(c, plot, field, SEEDS, step=STEP, steps=STEPS, arrow_at=0.5)
    for n in range(TURNS):
        x = -LENGTH / 2 + LENGTH * (n + 0.5) / TURNS
        current_mark(c, *plot.px(x, RADIUS), into=False, r=MARK_R)
        current_mark(c, *plot.px(x, -RADIUS), into=True, r=MARK_R)
    return c.render()
