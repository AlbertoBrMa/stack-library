"""Capítulo 23: ejes de las fases, ejes alfa-beta y un vector espacial con sus proyecciones."""

from figures.geometry import polar
from figures.mach_drives import axes_pair, vector
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

ALPHA = "\N{GREEK SMALL LETTER ALPHA}"
BETA = "\N{GREEK SMALL LETTER BETA}"
MINUS = "\N{MINUS SIGN}"

CENTER = (300.0, 250.0)
SCALE = 90.0  # píxeles por amperio


def draw() -> str:
    c = Canvas(600, 500)
    for k, name in enumerate("abc"):
        end = polar(CENTER, 200, 120 * k)
        c.line([polar(CENTER, 60, 120 * k + 180), end], color=MUTE, dashed=True)
        x, y = polar(CENTER, 214, 120 * k - (8 if k == 0 else 0))
        c.text(x, y, f"eje {name}", TextStyle(size=SMALL_SIZE, color=MUTE))
    axes_pair(c, CENTER, 230, 0, (ALPHA, BETA), color=INK)
    tip = vector(c, CENTER, 2 * SCALE, 30, color=BLUE, label="i = 2 A a 30°", label_gap=46)
    c.line([tip, (tip[0], CENTER[1])], color=YEL, dashed=True)
    c.line([tip, (CENTER[0], tip[1])], color=YEL, dashed=True)
    c.text(tip[0], CENTER[1] + 16, f"i{ALPHA} = 1,73 A",
           TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(CENTER[0] - 8, tip[1], f"i{BETA} = 1 A",
           TextStyle(size=SMALL_SIZE, color=YEL, anchor="end"))
    c.text(20, 485, f"corrientes de fase en ese instante: ia = 1,73 A, ib = 0, ic = {MINUS}1,73 A",
           TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    return c.render()
