"""Capítulo 9: una carga frente a un plano a masa y su carga imagen."""

from figures.em_electro import MINUS, Seeds, Tracing, draw_seeded, either, near, outside
from figures.em_fields import Grid, charge
from figures.em_laplace import equipotentials, ground_plane
from figures.em_model_constants import K_COULOMB
from figures.em_model_electro import Charge, point_field, point_potential
from figures.plot_axes import Plot
from figures.style import MUTE, SMALL_SIZE, STROKE, THIN
from figures.svg import Canvas, TextStyle

PLOT = Plot(20, 20, 520, 360, (-3.25, 3.25), (-1.5, 3.0))
D = 1.0                                       # altura de la carga: la unidad de la figura
Q = 1 / K_COULOMB                             # así el potencial de la carga vale 1/r
PAIR = [Charge(Q, 0.0, D), Charge(-Q, 0.0, -D)]
LEVELS = (0.25, 0.5, 1.0, 2.0)
LINES = Seeds(0.0, D, 0.12, 14, phase=0.11)
TRACE = Tracing(step=0.03, steps=900)
IMAGE_R = 9.0


def above(x: float, y: float) -> bool:
    return y < 0


def image(c: Canvas) -> None:
    cx, cy = PLOT.px(0.0, -D)
    c.ellipse(cx, cy, IMAGE_R, IMAGE_R, fill="none", stroke=MUTE)
    c.line([(cx - IMAGE_R / 2, cy), (cx + IMAGE_R / 2, cy)], color=MUTE, width=STROKE)
    c.line([PLOT.px(0, -0.1), PLOT.px(0, -D + 0.2)], color=MUTE, width=THIN, dashed=True)
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(cx + 16, cy, f"imagen {MINUS}q", small)
    c.text(cx + 16, cy + 17, "(solo sirve para calcular lo de arriba)", small)


def heights(c: Canvas) -> None:
    x = PLOT.x(-0.35)
    c.arrow([PLOT.px(-0.35, 0), PLOT.px(-0.35, D)], width=THIN, start=True)
    PLOT.label(c, -0.62, D / 2, "d")
    c.arrow([PLOT.px(-0.35, 0), PLOT.px(-0.35, -D)], color=MUTE, width=THIN, start=True)
    c.text(x - 6, PLOT.y(-D / 2), "d", TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(560, 400)
    grid = Grid(-3.25, 3.25, 0.0, 3.0, 131, 61)
    equipotentials(c, PLOT, point_potential(PAIR), grid, LEVELS, dashed=True)
    stop = either(outside(PLOT), above, near([(0.0, D)], 0.05))
    draw_seeded(c, PLOT, point_field(PAIR), LINES, TRACE, stop)
    ground_plane(c, PLOT.left, PLOT.right, PLOT.y(0))
    charge(c, PLOT, 0.0, D, positive=True)
    PLOT.label(c, 0.16, D + 0.2, "+q")
    image(c)
    heights(c)
    c.text(PLOT.right, PLOT.y(0) + 22, "plano conductor a 0 V",
           TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))
    return c.render()
