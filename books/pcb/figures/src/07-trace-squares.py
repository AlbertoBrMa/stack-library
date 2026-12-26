"""Capítulo 7: la resistencia de una pista se cuenta en cuadrados."""

from figures.pcb_copper import COPPER, DIELECTRIC
from figures.style import BLUE, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

MU = "\N{MICRO SIGN}"
SIDE = 46
X0 = 90
COUNT = 10
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def plan(c: Canvas, top: float) -> None:
    c.text(20, top, "Vista en planta", TextStyle(anchor="start", weight="600"))
    y = top + 50
    for k in range(COUNT):
        x = X0 + k * SIDE
        c.rect(x, y, SIDE, SIDE, tone=COPPER, radius=0, width=THIN)
        label = (
            "n" if k == COUNT - 1 else ("\N{HORIZONTAL ELLIPSIS}" if k == COUNT - 2 else str(k + 1))
        )
        c.text(
            x + SIDE / 2,
            y + SIDE / 2,
            label,
            TextStyle(size=SMALL_SIZE, color="var(--bg, #faf8f4)"),
        )
    right = X0 + COUNT * SIDE
    c.arrow([(30, y + SIDE / 2), (X0 - 4, y + SIDE / 2)], color=BLUE)
    c.text(40, y + SIDE / 2 - 14, "I", TextStyle(color=BLUE, weight="600"))
    c.arrow([(X0, y - 14), (right, y - 14)], color=MUTE, width=THIN, start=True)
    c.text((X0 + right) / 2, y - 26, "L", SMALL)
    c.arrow([(right + 14, y), (right + 14, y + SIDE)], color=MUTE, width=THIN, start=True)
    c.text(right + 24, y + SIDE / 2, "w", TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    c.text(
        X0,
        y + SIDE + 22,
        f"cada cuadrado vale \N{GREEK SMALL LETTER RHO}/t, unos 0,49 m\N{OHM SIGN} con 35 {MU}m",
        TextStyle(anchor="start", size=SMALL_SIZE),
    )
    c.text(
        X0,
        y + SIDE + 40,
        "la pista entera: R = n \N{MULTIPLICATION SIGN} \N{GREEK SMALL LETTER RHO}/t, con n = L/w",
        TextStyle(anchor="start", size=SMALL_SIZE),
    )


def section(c: Canvas, top: float) -> None:
    c.text(20, top, "Corte (grueso exagerado)", TextStyle(anchor="start", weight="600"))
    y = top + 50
    c.rect(150, y, 120, 16, tone=COPPER, radius=0, width=THIN)
    c.rect(90, y + 16, 300, 44, tone=DIELECTRIC, radius=0, width=THIN)
    c.text(240, y + 40, "FR-4", SMALL)
    c.arrow([(150, y - 12), (270, y - 12)], color=MUTE, width=THIN, start=True)
    c.text(210, y - 24, "w", SMALL)
    c.line([(270, y), (300, y)], color=MUTE, width=THIN)
    c.line([(270, y + 16), (300, y + 16)], color=MUTE, width=THIN)
    c.text(306, y + 8, f"t = 35 {MU}m", TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(640, 300)
    plan(c, 20)
    section(c, 190)
    return c.render()
