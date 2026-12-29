"""Capítulo 12: líneas de B de una espira circular, en un corte que contiene su eje."""

from figures.em_fields import current_mark, tag
from figures.em_magneto import axis, draw_lines
from figures.em_model_magneto import loop_field
from figures.plot_axes import Plot
from figures.style import MUTE
from figures.svg import Canvas

RADIUS = 1.0
SPAN = 2.3
MARK_R = 6.0
LABEL_DROP = 0.5
SEEDS = [(x * RADIUS, 0.0) for x in (-0.9, -0.75, -0.55, -0.3, 0.0, 0.3, 0.55, 0.75, 0.9)]
STEP = 0.01
STEPS = 2000


def field(x: float, z: float) -> tuple[float, float]:
    b_rho, b_z = loop_field(RADIUS, x, z)
    return (b_rho if x >= 0 else -b_rho), b_z


def draw() -> str:
    c = Canvas(460, 460)
    plot = Plot(20, 20, 420, 420, (-SPAN, SPAN), (-SPAN, SPAN))
    axis(c, plot, (0.0, -SPAN), (0.0, SPAN))
    draw_lines(c, plot, field, SEEDS, step=STEP, steps=STEPS, arrow_at=0.3)
    for x, into in ((-RADIUS, False), (RADIUS, True)):
        current_mark(c, *plot.px(x, 0.0), into, r=MARK_R)
    tag(c, plot, 0.12, SPAN - 0.12, "z", MUTE)
    tag(c, plot, -RADIUS, -LABEL_DROP, "I sale")
    tag(c, plot, RADIUS, -LABEL_DROP, "I entra")
    return c.render()
