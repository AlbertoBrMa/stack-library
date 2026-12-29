"""Capítulo 12: el efecto Hall en una tira vista desde arriba, con B saliendo del papel."""

from figures.em_fields import current_mark
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, WARM, YEL
from figures.svg import Canvas, TextStyle

BAR = (90.0, 90.0, 360.0, 140.0)                 # x, y, ancho, alto de la tira
DOTS_X = (130.0, 200.0, 270.0, 340.0, 410.0)
DOTS_Y = (125.0, 195.0)
SIGN_X = (120.0, 170.0, 220.0, 270.0, 320.0, 370.0, 420.0)
ELECTRON_PATH = [(400.0, 160.0), (330.0, 165.0), (270.0, 182.0), (230.0, 215.0)]
MARK_R = 5.0
METER = (520.0, 160.0, 18.0)                     # centro y radio del voltímetro


def draw() -> str:
    c = Canvas(580, 320)
    x, y, w, h = BAR
    c.rect(x, y, w, h, tone=WARM, radius=2)
    for dx in DOTS_X:
        for dy in DOTS_Y:
            current_mark(c, dx, dy, into=False, r=MARK_R, fill="none")
    for sx in SIGN_X:
        c.text(sx, y + 12, "+", TextStyle(color=INK))
        c.text(sx, y + h - 12, "\N{MINUS SIGN}", TextStyle(color=INK))
    c.arrow([(20, y + h / 2), (x - 6, y + h / 2)], color=INK)
    c.arrow([(x + w + 6, y + h / 2 - 40), (x + w + 40, y + h / 2 - 40)], color=INK)
    c.text(40, y + h / 2 - 16, "I")
    c.line(ELECTRON_PATH, color=BLUE)
    c.arrow(ELECTRON_PATH[-2:], color=BLUE)
    c.text(300, 150, "electrones", TextStyle(color=BLUE, size=SMALL_SIZE))
    mx, my, mr = METER
    tap = x + w - 20
    c.line([(tap, y), (tap, y - 30), (mx, y - 30), (mx, my - mr)], width=THIN)
    c.line([(tap, y + h), (tap, y + h + 30), (mx, y + h + 30), (mx, my + mr)], width=THIN)
    c.circle(mx, my, mr, fill="none", stroke=INK)
    c.text(mx, my, "V")
    c.text(mx - 26, my, "VH", TextStyle(anchor="end"))
    c.text(x, y + h + 56, "B sale del papel (puntos); grosor t, perpendicular al papel",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    c.text(x, 30, "VH = I\N{MIDDLE DOT}B / (n\N{MIDDLE DOT}q\N{MIDDLE DOT}t)",
           TextStyle(anchor="start", color=YEL))
    return c.render()
