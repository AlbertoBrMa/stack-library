"""Capítulo 14: modo diferencial y modo común en un par de microstrips."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

W = 640
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def section(c: Canvas, x0: float, title: str, signs: tuple[str, str], note: str) -> None:
    c.text(x0 + 140, 20, title, TextStyle(weight="600"))
    c.rect(x0, 118, 280, 40, tone=Tone(YEL_BG, "none"), radius=0)
    c.rect(x0, 158, 280, 8, tone=Tone(MUTE, "none"), radius=1)
    for k, sign in enumerate(signs):
        x = x0 + 100 + k * 80
        c.rect(x - 22, 110, 44, 8, tone=Tone(INK, "none"), radius=1)
        color = BLUE if sign == "+" else YEL
        c.circle(x, 76, 13, fill="none", stroke=color)
        mark = "\N{DOT OPERATOR}" if sign == "+" else "\N{MULTIPLICATION SIGN}"
        c.text(x, 76, mark, TextStyle(color=color, weight="600"))
        c.text(x, 46, "+V/2" if sign == "+" else ("\N{MINUS SIGN}V/2" if k else "+V/2"),
               TextStyle(size=SMALL_SIZE, color=color))
    c.text(x0 + 140, 186, note, SMALL)


def draw() -> str:
    c = Canvas(W, 220)
    section(c, 20, "Modo diferencial (impar)", ("+", "-"),
            "las corrientes van en sentidos opuestos")
    section(c, 340, "Modo común (par)", ("+", "+"),
            "las dos van en el mismo sentido")
    c.line([(320, 30), (320, 190)], color=MUTE, width=THIN, dashed=True)
    return c.render()
