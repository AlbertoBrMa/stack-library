"""Capítulo 6: la estructura de un MOSFET de canal N (sustrato P, islas N++, óxido y puerta)."""

from figures.style import ACCENT, BLUE, INK, MUTE, MUTED, SMALL_SIZE, SOLID, WARM
from figures.svg import Canvas, TextStyle

WIDTH = 520
SURFACE = 96
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def terminal(c: Canvas, x: float, y_from: float, label: str) -> None:
    c.line([(x, y_from), (x, 34)])
    c.circle(x, 34, 3, fill=INK)
    c.text(x, 16, label)


def draw() -> str:
    c = Canvas(WIDTH, 290)
    c.rect(20, SURFACE, WIDTH - 40, 150, tone=WARM, radius=0)
    c.text(WIDTH / 2, SURFACE + 112, "sustrato P", TextStyle(weight="bold"))
    for x in (50, 350):
        c.rect(x, SURFACE, 120, 52, tone=ACCENT, radius=0)
        c.text(x + 60, SURFACE + 26, "N++", TextStyle(weight="bold"))
    # Canal (cuando se forma): una capa fina bajo el óxido, entre las dos islas.
    c.rect(170, SURFACE, 180, 14, tone=ACCENT, radius=0, dashed=True)
    c.text(260, SURFACE + 30, "canal N (si V_GS > V_T)", TextStyle(size=SMALL_SIZE, color=BLUE))
    # Óxido y puerta encima.
    c.rect(160, SURFACE - 18, 200, 18, tone=MUTED, radius=0)
    c.text(260, SURFACE - 9, "óxido aislante", SMALL)
    c.rect(172, SURFACE - 44, 176, 26, tone=SOLID, radius=0)
    c.text(260, SURFACE - 31, "puerta", TextStyle(color=SOLID.text))
    terminal(c, 110, SURFACE, "fuente (S)")
    terminal(c, 260, SURFACE - 44, "puerta (G)")
    terminal(c, 410, SURFACE, "drenador (D)")
    c.line([(WIDTH / 2, SURFACE + 150), (WIDTH / 2, SURFACE + 170)])
    c.circle(WIDTH / 2, SURFACE + 170, 3, fill=INK)
    c.text(WIDTH / 2 + 10, SURFACE + 172, "sustrato (B)", TextStyle(anchor="start"))
    return c.render()
