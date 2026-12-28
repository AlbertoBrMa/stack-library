"""Capítulo 23: los ejes d-q girados un ángulo θ y el vector de corriente sobre el eje q."""

import math

from figures.geometry import polar
from figures.mach_drives import axes_pair, vector
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

ALPHA = "\N{GREEK SMALL LETTER ALPHA}"
BETA = "\N{GREEK SMALL LETTER BETA}"
MINUS = "\N{MINUS SIGN}"

CENTER = (300.0, 270.0)
SCALE = 90.0
THETA = 35.0


def draw() -> str:
    c = Canvas(600, 480)
    axes_pair(c, CENTER, 230, 0, (ALPHA, BETA), color=MUTE)
    axes_pair(c, CENTER, 230, THETA, ("d", "q"), color=BLUE)
    tip = vector(c, CENTER, 2 * SCALE, THETA + 90, color=INK)
    c.text(tip[0] - 10, tip[1] + 14, "i = 2 A", TextStyle(size=SMALL_SIZE, anchor="end"))
    c.line([tip, (tip[0], CENTER[1])], color=YEL, dashed=True)
    c.line([tip, (CENTER[0], tip[1])], color=YEL, dashed=True)
    a = 2 * math.cos(math.radians(THETA + 90))
    b = 2 * math.sin(math.radians(THETA + 90))
    c.text(tip[0], CENTER[1] + 16, f"i{ALPHA} = {a:.2f} A".replace(".", ",").replace("-", MINUS),
           TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(CENTER[0] + 8, tip[1] - 12, f"i{BETA} = {b:.2f} A".replace(".", ","),
           TextStyle(size=SMALL_SIZE, color=YEL, anchor="start"))
    arc = [polar(CENTER, 70, k * THETA / 12) for k in range(13)]
    c.arrow(arc, color=BLUE)
    x, y = polar(CENTER, 86, THETA / 2)
    c.text(x, y, "θ", TextStyle(size=SMALL_SIZE, color=BLUE, italic=True))
    c.text(20, 445, "d y q giran con el rotor a ω; sobre ellos, id = 0 e iq = 2 A, constantes",
           TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    return c.render()
