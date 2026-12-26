"""Capítulo 9: la vuelta por el camino de menor resistencia o por debajo de la pista."""

from figures.style import BLUE, BLUE_BG, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, Point, TextStyle

W = 640
VIEW = 220
TRACE = 6.0
PART = Tone("var(--bg, #faf8f4)", "var(--ink, #1c1f24)")
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def route(top: float) -> list[Point]:
    """La pista en U de A a B, rodeando el conector."""
    y = top + 160
    return [(170, y), (170, top + 60), (470, top + 60), (470, y)]


def panel(c: Canvas, top: float, title: str) -> None:
    c.text(20, top + 14, title, TextStyle(anchor="start", weight="600"))
    c.rect(60, top + 30, W - 120, 170, tone=Tone("none", MUTE), radius=8, width=THIN)
    c.text(
        W - 60,
        top + 14,
        "plano de masa en la cara de abajo",
        TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE),
    )
    c.rect(250, top + 90, 140, 50, tone=PART, radius=4)
    c.text(320, top + 115, "conector", TextStyle(size=SMALL_SIZE))
    pts = route(top)
    c.line(pts, color=YEL, width=TRACE)
    for (x, y), name in ((pts[0], "A"), (pts[-1], "B")):
        c.circle(x, y, 6, fill=YEL)
        c.text(x, y + 18, name, TextStyle(size=SMALL_SIZE, weight="600"))


def low(c: Canvas, top: float) -> None:
    panel(c, top, "En continua: por el camino de menor resistencia")
    y = top + 160
    c.polygon([(170, y - 14), (470, y - 14), (470, y + 10), (170, y + 10)], fill=BLUE_BG)
    c.arrow([(462, y - 2), (178, y - 2)], color=BLUE)
    c.text(320, y + 26, "vuelta casi en línea recta", TextStyle(size=SMALL_SIZE, color=BLUE))
    c.text(320, top + 76, "lazo grande: toda el área de la U", SMALL)


def high(c: Canvas, top: float) -> None:
    panel(c, top, "En alta frecuencia: justo debajo de la pista")
    pts = route(top)
    offset = [(x + (12 if x > W / 2 else -12), y) for x, y in pts]
    offset[1] = (offset[1][0], offset[1][1] - 12)
    offset[2] = (offset[2][0], offset[2][1] - 12)
    c.arrow(list(reversed(offset)), color=BLUE)
    c.text(
        320, top + 40, "vuelta bajo la pista: lazo mínimo", TextStyle(size=SMALL_SIZE, color=BLUE)
    )


def draw() -> str:
    c = Canvas(W, 2 * VIEW)
    low(c, 0)
    high(c, VIEW)
    return c.render()
