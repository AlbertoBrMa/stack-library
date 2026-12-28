"""Capítulo 6: el π nominal y el π equivalente de una línea larga."""

from figures.grid_lines import PiLabels, pi_section
from figures.style import ACCENT, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

TITLE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def draw() -> str:
    c = Canvas(560, 350)
    c.text(20, 22, "π nominal", TITLE)
    pi_section(c, 90, 470, 70, 90,
               PiLabels("Z = z·l", "Y/2", "Y/2", "Vs", "Vr"))
    c.text(20, 192, "π equivalente (línea larga)", TITLE)
    exact = "Z' = Zc·senh(\N{GREEK SMALL LETTER GAMMA}l)"
    pi_section(c, 90, 470, 240, 90, PiLabels(exact, "Y'/2", "Y'/2", "Vs", "Vr"), tone=ACCENT)
    formula = "Y'/2 = tanh(\N{GREEK SMALL LETTER GAMMA}l/2) / Zc"
    c.text(540, 192, formula, TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
