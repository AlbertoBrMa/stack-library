"""Capítulo 26: el hexágono de tensiones del inversor con 12 V de bus y los vectores saturados."""

import math

from figures.geometry import polar
from figures.mach_foc import space_vector
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

SCALE = 20.0          # píxeles por voltio
ORIGIN = (300.0, 230.0)


def draw() -> str:
    c = Canvas(600, 460)
    hexagon = [polar(ORIGIN, 8 * SCALE, 60 * k) for k in range(7)]
    c.line(hexagon, color=INK)
    r = 12 / math.sqrt(3) * SCALE
    c.circle(ORIGIN[0], ORIGIN[1], r, fill="none", stroke=MUTE)
    c.line([(ORIGIN[0] - 210, ORIGIN[1]), (ORIGIN[0] + 220, ORIGIN[1])], color=MUTE, width=1)
    c.line([(ORIGIN[0], ORIGIN[1] + 200), (ORIGIN[0], ORIGIN[1] - 200)], color=MUTE, width=1)
    note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    c.text(ORIGIN[0] + 226, ORIGIN[1] + 14, "\N{GREEK SMALL LETTER ALPHA}", note)
    c.text(ORIGIN[0] + 6, ORIGIN[1] - 206, "β", note)
    for angle in (0, 30):
        c.arrow([ORIGIN, polar(ORIGIN, 10 * SCALE, angle)], color=YEL, dashed=True)
    space_vector(c, ORIGIN, polar(ORIGIN, 8 * SCALE, 0), "", color=BLUE)
    c.text(ORIGIN[0] + 100, ORIGIN[1] + 34, "8 V (vértice)",
           TextStyle(size=SMALL_SIZE, color=BLUE, anchor="start"))
    space_vector(c, ORIGIN, polar(ORIGIN, r, 30), "6,93 V (lado)", color=BLUE,
                 offset=(-118, -4))
    space_vector(c, ORIGIN, polar(ORIGIN, 3 * SCALE, 0), "", color=INK)
    c.text(ORIGIN[0] + 8, ORIGIN[1] + 16, "3 V: pasa", TextStyle(size=SMALL_SIZE, anchor="start"))
    yel = TextStyle(size=SMALL_SIZE, color=YEL, anchor="start")
    c.text(polar(ORIGIN, 10 * SCALE, 0)[0] - 40, ORIGIN[1] - 14, "10 V pedidos", yel)
    c.text(polar(ORIGIN, 10 * SCALE, 30)[0] + 4, polar(ORIGIN, 10 * SCALE, 30)[1] - 4,
           "10 V pedidos", yel)
    c.text(ORIGIN[0] - 160, ORIGIN[1] + 200, "círculo inscrito: 12/√3 = 6,93 V", note)
    c.text(ORIGIN[0] - 160, ORIGIN[1] + 218, "hexágono: 2/3 · 12 = 8 V en los vértices", note)
    return c.render()
