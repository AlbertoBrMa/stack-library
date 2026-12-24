"""Capítulo 13: el condensador de placas paralelas, su campo y sus símbolos."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, STROKE
from figures.svg import Canvas, TextStyle

PLATE_X = (110, 330)
TOP = 40
BOTTOM = 130
CHARGES = 7
LEFT = TextStyle(anchor="start")
NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
SYMBOL_Y = 210


def plates(c: Canvas) -> None:
    x0, x1 = PLATE_X
    step = (x1 - x0) / (CHARGES - 1)
    for y, name, sign in ((TOP, "placa A", "+"), (BOTTOM, "placa B", "\N{MINUS SIGN}")):
        c.line([(x0 - 10, y), (x1 + 10, y)], width=4)
        c.text(x0 - 22, y, name, TextStyle(anchor="end"))
        for k in range(CHARGES):
            label_y = y - 13 if sign == "+" else y + 13
            c.text(x0 + k * step, label_y, sign, TextStyle(weight="bold"))
    for k in range(CHARGES):
        x = x0 + k * step
        c.arrow([(x, TOP + 6), (x, BOTTOM - 6)], color=BLUE)
    c.text(x1 + 26, (TOP + BOTTOM) / 2, "líneas de campo", NOTE)


def capacitor(c: Canvas, x: float, *, polar: bool) -> None:
    """Símbolo horizontal: cables a los lados y dos placas; la del electrolítico, curva."""
    y = SYMBOL_Y
    c.line([(x, y), (x + 40, y)])
    c.line([(x + 40, y - 14), (x + 40, y + 14)], width=STROKE * 1.5)
    if polar:
        c.path(f"M {x + 56} {y - 14} Q {x + 48} {y} {x + 56} {y + 14}", width=STROKE * 1.5)
        c.line([(x + 51, y), (x + 92, y)])
        c.text(x + 30, y - 16, "+", TextStyle(size=SMALL_SIZE))
    else:
        c.line([(x + 50, y - 14), (x + 50, y + 14)], width=STROKE * 1.5)
        c.line([(x + 50, y), (x + 90, y)])


def draw() -> str:
    c = Canvas(480, SYMBOL_Y + 36)
    plates(c)
    c.text(20, SYMBOL_Y, "símbolo:", TextStyle(anchor="start", color=INK))
    capacitor(c, 90, polar=False)
    c.text(222, SYMBOL_Y, "electrolítico:", LEFT)
    capacitor(c, 330, polar=True)
    return c.render()
