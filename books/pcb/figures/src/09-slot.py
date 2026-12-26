"""Capítulo 9: una ranura en el plano bajo una pista de reloj."""

from figures.style import BLUE, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

W = 640
VIEW = 210
TRACE = 6.0
PART = Tone("var(--bg, #faf8f4)", "var(--ink, #1c1f24)")
SLOT_X = 320
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def panel(c: Canvas, top: float, title: str) -> float:
    c.text(20, top + 14, title, TextStyle(anchor="start", weight="600"))
    c.rect(60, top + 30, W - 120, 170, tone=Tone("none", MUTE), radius=8, width=THIN)
    y = top + 80
    c.line([(80, y), (W - 80, y)], color=YEL, width=TRACE)
    c.text(
        90, y - 16, "SCK (cara de arriba)", TextStyle(anchor="start", size=SMALL_SIZE, color=YEL)
    )
    return y


def slotted(c: Canvas, top: float) -> None:
    y = panel(c, top, "Con una ranura en el plano bajo la pista")
    c.rect(
        SLOT_X - 6, top + 44, 12, 130, tone=Tone("var(--bg, #faf8f4)", MUTE), radius=3, width=THIN
    )
    bottom = top + 184
    c.arrow(
        [
            (W - 90, y + 12),
            (SLOT_X + 20, y + 12),
            (SLOT_X + 20, bottom),
            (SLOT_X - 20, bottom),
            (SLOT_X - 20, y + 12),
            (90, y + 12),
        ],
        color=BLUE,
    )
    c.text(
        SLOT_X + 30,
        top + 150,
        "la vuelta rodea la ranura",
        TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE),
    )
    c.rect(190, top + 120, 70, 34, tone=PART, radius=4)
    c.text(225, top + 137, "ADC", TextStyle(size=SMALL_SIZE, weight="600"))
    c.line([(260, top + 137), (SLOT_X - 20, top + 137)], color=MUTE, width=THIN)
    c.circle(SLOT_X - 20, top + 137, 3, fill=MUTE)
    c.text(225, top + 168, "su masa, en el rodeo", SMALL)


def bridged(c: Canvas, top: float) -> None:
    y = panel(c, top, "La ranura cerrada bajo la pista")
    c.rect(
        SLOT_X - 6, top + 100, 12, 74, tone=Tone("var(--bg, #faf8f4)", MUTE), radius=3, width=THIN
    )
    c.arrow([(W - 90, y + 12), (90, y + 12)], color=BLUE)
    c.text(
        SLOT_X + 30,
        y + 30,
        "la vuelta sigue recta bajo la pista",
        TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE),
    )
    c.rect(180, top + 120, 70, 34, tone=PART, radius=4)
    c.text(215, top + 137, "ADC", TextStyle(size=SMALL_SIZE, weight="600"))


def draw() -> str:
    c = Canvas(W, 2 * VIEW)
    slotted(c, 0)
    bridged(c, VIEW)
    return c.render()
