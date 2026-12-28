"""Capítulo 11: el vector espacial de la fmm en tres instantes."""

import math

from figures.mach_induction import Arrow, vector_diagram
from figures.plot_axes import decimal
from figures.style import BLUE, INK, SMALL_SIZE
from figures.svg import Canvas, TextStyle

SCALE = 52.0
INSTANTS = (0, 60, 120)
HEIGHT = 270
LEFT = TextStyle(anchor="start", size=SMALL_SIZE)


def draw() -> str:
    c = Canvas(440, HEIGHT * len(INSTANTS))
    for row, wt in enumerate(INSTANTS):
        center = (280.0, HEIGHT * row + HEIGHT / 2)
        arrows = []
        top = center[1] - 60
        c.text(20, top, f"\N{GREEK SMALL LETTER OMEGA}t = {wt}°",
               TextStyle(anchor="start", size=SMALL_SIZE + 2, weight="bold"))
        for k, name in enumerate("abc"):
            value = math.cos(math.radians(wt - 120 * k))
            angle = 120 * k if value >= 0 else 120 * k + 180
            arrows.append(Arrow(abs(value), angle, "", INK))
            sign = "+" if value >= 0 else ""
            c.text(20, top + 26 + 18 * k, f"i{name} = {sign}{decimal(round(value, 1))}", LEFT)
        c.text(20, top + 26 + 54, "suma = 1,5", TextStyle(anchor="start", size=SMALL_SIZE,
                                                          color=BLUE))
        arrows.append(Arrow(1.5, wt, "1,5", BLUE))
        vector_diagram(c, center, SCALE, arrows, phase_axes=2.1, locus=1.5, label_gap=16)
    return c.render()
