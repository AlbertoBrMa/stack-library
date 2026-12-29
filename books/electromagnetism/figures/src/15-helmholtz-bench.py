"""Capítulo 15: corte del montaje de las bobinas de Helmholtz con la sonda en el eje."""

from figures.em_fields import tag
from figures.em_magneto import Section, axis, draw_lines, winding
from figures.em_model_magneto import HELMHOLTZ
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, WARM
from figures.svg import Canvas, TextStyle

PAIR = HELMHOLTZ.pair
MM = 1e3
SPAN_X = 120.0             # mm
SPAN_Y = 100.0
WIND_W, WIND_H = 8.6, 12.9  # mm, corte del bobinado (10 por 15 espiras de 0,86 mm)
SEEDS = [(0.0, y) for y in (-45.0, -25.0, 0.0, 25.0, 45.0)]
STEP = 0.8
STEPS = 600
SENSOR = (16.0, 6.0)       # mm, ancho y alto del carro en el dibujo
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def field(x: float, y: float) -> tuple[float, float]:
    b_rho, b_z = PAIR.field(1.0, abs(y) / MM, x / MM)
    return b_z, (b_rho if y >= 0 else -b_rho)


def windings(c: Canvas, plot: Plot) -> None:
    radius, half = PAIR.radius * MM, PAIR.spacing * MM / 2
    for z in (-half, half):
        winding(c, plot, Section(z, radius, WIND_W, WIND_H, into=False))
        winding(c, plot, Section(z, -radius, WIND_W, WIND_H, into=True))


def dimensions(c: Canvas, plot: Plot) -> None:
    radius, half = PAIR.radius * MM, PAIR.spacing * MM / 2
    y_dim = radius + 18
    c.arrow([plot.px(-half, y_dim), plot.px(half, y_dim)], color=MUTE, width=THIN, start=True)
    c.text(*plot.px(0.0, y_dim + 6), "d = R = 75 mm", SMALL)
    x_dim = -SPAN_X + 12
    c.arrow([plot.px(x_dim, 0.0), plot.px(x_dim, radius)], color=MUTE, width=THIN)
    c.text(*plot.px(x_dim + 4, radius / 2), "R", TextStyle(anchor="start", color=MUTE))


def sensor(c: Canvas, plot: Plot) -> None:
    w, h = SENSOR
    left, top = plot.px(-w / 2, h / 2)
    right, bottom = plot.px(w / 2, -h / 2)
    c.rect(left, top, right - left, bottom - top, tone=WARM, radius=2)
    c.arrow([plot.px(12.0, -14.0), plot.px(40.0, -14.0)], color=INK, width=THIN)
    tag(c, plot, 46.0, -14.0, "z")
    c.arrow([plot.px(-14.0, -12.0), plot.px(-14.0, -38.0)], color=INK, width=THIN)
    tag(c, plot, -22.0, -42.0, "\N{GREEK SMALL LETTER RHO}")
    tag(c, plot, 0.0, 14.0, "sonda Hall", INK)


def draw() -> str:
    c = Canvas(600, 520)
    plot = Plot(20, 20, 560, 560 * SPAN_Y / SPAN_X, (-SPAN_X, SPAN_X), (-SPAN_Y, SPAN_Y))
    axis(c, plot, (-SPAN_X, 0.0), (SPAN_X, 0.0))
    draw_lines(c, plot, field, SEEDS, step=STEP, steps=STEPS, color=BLUE, arrow_at=0.6)
    windings(c, plot)
    dimensions(c, plot)
    sensor(c, plot)
    return c.render()
