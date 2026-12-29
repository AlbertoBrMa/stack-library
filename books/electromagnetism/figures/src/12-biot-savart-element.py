"""Capítulo 12: geometría de la ley de Biot-Savart (trozo dl, vector R y campo dB en P)."""

from figures.em_fields import current_mark
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, STROKE, THIN, YEL
from figures.svg import Canvas, TextStyle

WIRE = "M 40 300 C 120 120, 260 60, 420 90"
ELEMENT = ((150.0, 168.0), (196.0, 132.0))      # trozo dl, tangente al hilo
CURRENT = ((300.0, 82.0), (360.0, 80.0))        # flecha de I sobre el hilo
POINT_P = (400.0, 250.0)
MARK_R = 8.0
LEFT = TextStyle(anchor="start")
FORMULA = "|dB| = \u03bc0\u00b7I\u00b7dl\u00b7sen \u03b1 / (4\u03c0\u00b7R\u00b2)"
NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    c = Canvas(500, 340)
    c.path(WIRE, stroke=INK, width=STROKE)
    c.arrow(list(CURRENT), color=INK)
    c.text(330, 60, "I")
    c.arrow(list(ELEMENT), color=YEL, width=3)
    c.text(150, 128, "d\N{LATIN SMALL LETTER L}", TextStyle(color=YEL))
    middle = ((ELEMENT[0][0] + ELEMENT[1][0]) / 2, (ELEMENT[0][1] + ELEMENT[1][1]) / 2)
    end = (POINT_P[0] - MARK_R - 2, POINT_P[1] - 4)
    c.arrow([middle, end], color=MUTE, width=THIN, dashed=True)
    c.text(290, 222, "R", TextStyle(color=MUTE))
    current_mark(c, *POINT_P, into=False, r=MARK_R, fill="none")
    c.text(POINT_P[0] + 16, POINT_P[1], "P", LEFT)
    c.text(POINT_P[0] - 40, POINT_P[1] + 28, "dB sale del papel", NOTE)
    c.text(40, 316, FORMULA, TextStyle(anchor="start", color=BLUE))
    c.text(40, 30, "\N{GREEK SMALL LETTER ALPHA}: ángulo entre dl y R", NOTE)
    return c.render()
