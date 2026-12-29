"""Capítulo 15: curvas donde |B| se aparta del valor del centro un ±0,1 % y un ±1 %."""

import math

from figures.em_fields import Grid, contour, draw_contour, tag
from figures.em_magneto import Section, axis, winding
from figures.em_model_magneto import HELMHOLTZ
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

PAIR = HELMHOLTZ.pair
MM = 1e3
SPAN = 75.0                 # mm
TOP = 85.0                  # mm: cabe el bobinado entero, hasta 81,5 mm
WIND_W, WIND_H = 8.6, 12.9
GRID = Grid(-SPAN, SPAN, 0.0, 55.0, 241, 89)
LEVELS = [(-0.01, INK, False), (-0.001, BLUE, False), (0.001, BLUE, True), (0.01, INK, True)]
LABELS = [(0.0, 11.0, "0,1 %", BLUE), (0.0, 33.0, "1 %", INK)]
LEGEND = "continua: |B| por debajo del centro; discontinua: por encima"
B0 = PAIR.centre(1.0)


def deviation(z: float, rho: float) -> float:
    return math.hypot(*PAIR.field(1.0, rho / MM, z / MM)) / B0 - 1


def draw() -> str:
    c = Canvas(620, 420)
    plot = Plot(70, 30, 520, 300, (-SPAN, SPAN), (0.0, TOP))
    plot.frame(c, ticks([-75, -37.5, 0, 37.5, 75], unit="mm"), ticks([0, 25, 50, 75], unit="mm"),
               "posición a lo largo del eje, z", "distancia al eje, \N{GREEK SMALL LETTER RHO}")
    axis(c, plot, (-SPAN, 0.0), (SPAN, 0.0))
    for level, color, dashed in LEVELS:
        draw_contour(c, plot, contour(deviation, GRID, level), color=color, dashed=dashed)
    for z, rho, text, color in LABELS:
        tag(c, plot, z, rho, text, color)
    note = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(plot.left, plot.bottom + 64, LEGEND, note)
    for z in (-PAIR.spacing * MM / 2, PAIR.spacing * MM / 2):
        winding(c, plot, Section(z, PAIR.radius * MM, WIND_W, WIND_H, into=False))
    return c.render()
