"""Capítulo 14: dónde aparecen la diafonía en el extremo cercano y en el lejano, y su forma."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

W, H = 640, 330
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
X0, X1 = 150, 490
Y_AGG, Y_VIC = 70, 130


def resistor(c: Canvas, x: float, y: float, label: str, *, left: bool = False) -> None:
    """Resistencia horizontal en el extremo (x, y) de una pista, con su masa."""
    x0, x1 = (x - 44, x) if left else (x, x + 44)
    c.line([(x0, y), (x1, y)], color=INK, width=THIN)
    c.rect(x0 + 8, y - 7, 28, 14, tone=Tone("var(--bg, #faf8f4)", INK), radius=2, width=THIN)
    end = x0 if left else x1
    c.line([(end, y), (end, y + 14)], color=INK, width=THIN)
    for k, half in enumerate((9.0, 6.0, 3.0)):
        c.line([(end - half, y + 14 + 4 * k), (end + half, y + 14 + 4 * k)], color=INK, width=THIN)
    c.text((x0 + x1) / 2, y - 18, label, SMALL)


def draw() -> str:
    c = Canvas(W, H)
    c.rect(40, Y_AGG - 20, 70, 40, tone=Tone(BLUE_BG, BLUE))
    c.text(75, Y_AGG, "flanco", TextStyle(size=SMALL_SIZE))
    c.line([(110, Y_AGG), (X1, Y_AGG)], color=INK, width=3)
    c.line([(X0 - 20, Y_VIC), (X1, Y_VIC)], color=INK, width=3)
    resistor(c, X1, Y_AGG, "50 Ω")
    resistor(c, X0 - 20, Y_VIC, "50 Ω", left=True)
    resistor(c, X1, Y_VIC, "50 Ω")
    c.text(X0 + 10, Y_AGG - 16, "agresora", TextStyle(anchor="start", size=SMALL_SIZE))
    c.text(X0 + 10, Y_VIC - 14, "víctima", TextStyle(anchor="start", size=SMALL_SIZE))
    c.arrow([(260, Y_AGG - 30), (380, Y_AGG - 30)], color=BLUE)
    blue_left = TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE)
    c.text(390, Y_AGG - 30, "el flanco avanza", blue_left)
    c.text(X0 - 30, Y_VIC + 58, "extremo cercano", TextStyle(weight="600", size=SMALL_SIZE))
    c.text(X1 + 30, Y_VIC + 58, "extremo lejano", TextStyle(weight="600", size=SMALL_SIZE))
    # Forma de la NEXT: meseta de duración 2·td
    base, x = 260, 60
    c.line([(x, base), (x + 200, base)], color=MUTE, width=THIN)
    c.line([(x + 20, base), (x + 40, base - 40), (x + 140, base - 40), (x + 160, base)], color=BLUE)
    c.arrow([(x + 90, base + 14), (x + 40, base + 14)], color=MUTE, width=THIN)
    c.arrow([(x + 90, base + 14), (x + 140, base + 14)], color=MUTE, width=THIN)
    c.text(x + 90, base + 30, "dura 2·td", SMALL)
    c.text(x + 100, base - 56, "NEXT = Kb · V", TextStyle(size=SMALL_SIZE, color=BLUE))
    # Forma de la FEXT: pulso estrecho al cabo de td
    x = 380
    c.line([(x, base - 20), (x + 200, base - 20)], color=MUTE, width=THIN)
    c.line([(x + 110, base - 20), (x + 125, base + 14), (x + 140, base - 20)], color=YEL)
    c.text(x + 125, base - 56, "FEXT: pulso de la anchura del flanco",
           TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(x + 125, base - 40, "a td; crece con la longitud", TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(x + 160, base + 30, "en microstrip, negativo", SMALL)
    return c.render()
