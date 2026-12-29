"""Capítulo 14: refracción de las líneas de B en la frontera entre una ferrita y el aire."""

import math

from figures.plot_axes import decimal
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, WARM
from figures.svg import Canvas, TextStyle

WIDTH = 560
BORDER_Y = 200.0
MU_R = 2000.0
THETA_FERRITE = math.radians(89.0)
THETA_AIR = math.atan(math.tan(THETA_FERRITE) / MU_R)
CROSSINGS = (250.0, 340.0, 430.0)
RUN_BELOW = 230.0          # px recorridos dentro de la ferrita antes de cruzar
RUN_ABOVE = 110.0
EXAGGERATE = 6.0           # la pendiente real en la ferrita (1°) no se vería: se exagera
RULE = "tan \u03b82 / tan \u03b81 = \u03bc2 / \u03bc1"
NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def line_through(c: Canvas, x: float) -> None:
    slope_below = math.tan(math.pi / 2 - THETA_FERRITE) * EXAGGERATE
    start = (x - RUN_BELOW, BORDER_Y + RUN_BELOW * slope_below)
    top = (x + RUN_ABOVE * math.tan(THETA_AIR), BORDER_Y - RUN_ABOVE)
    c.line([start, (x, BORDER_Y)], color=BLUE)
    c.arrow([(x, BORDER_Y), top], color=BLUE)


def draw() -> str:
    c = Canvas(WIDTH, 300)
    c.rect(0, BORDER_Y, WIDTH, 100, tone=WARM, radius=0, width=THIN)
    c.line([(0, BORDER_Y), (WIDTH, BORDER_Y)], color=INK)
    for x in CROSSINGS:
        line_through(c, x)
    c.text(20, 30, "aire: \N{GREEK SMALL LETTER MU}r = 1", TextStyle(anchor="start"))
    c.text(20, 280, "ferrita: \N{GREEK SMALL LETTER MU}r = 2000", TextStyle(anchor="start"))
    c.text(20, 60, f"sale a {decimal(math.degrees(THETA_AIR), 1)}° de la normal", NOTE)
    c.text(20, 255, "entra a 89° de la normal (inclinación exagerada)", NOTE)
    right = TextStyle(anchor="end", size=SMALL_SIZE)
    c.text(WIDTH - 20, 30, "Bn igual a los dos lados; Ht también", right)
    c.text(WIDTH - 20, 52, RULE, right)
    return c.render()
