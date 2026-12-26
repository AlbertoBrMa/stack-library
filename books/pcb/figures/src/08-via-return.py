"""Capítulo 8: al cambiar de capa, la corriente de vuelta tiene que cambiar de plano."""

from figures.pcb_copper import COPPER, DIELECTRIC
from figures.style import BLUE, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

LEFT, RIGHT = 120, 600
L1, L2, L3, L4 = 70.0, 100.0, 196.0, 228.0  # y de cada capa de cobre
PLANE = 6.0
TRACE = 7.0
VIA_X = 330.0
CAP_X = (420.0, 470.0)
PART = Tone("var(--bg, #faf8f4)", "var(--ink, #1c1f24)")
SMALL = TextStyle(size=SMALL_SIZE)
NAME = TextStyle(anchor="end", size=SMALL_SIZE)


def board(c: Canvas) -> None:
    c.rect(LEFT, L1, RIGHT - LEFT, L4 - L1, tone=DIELECTRIC, radius=0, width=THIN)
    for y in (L2, L3):
        c.rect(LEFT, y, RIGHT - LEFT, PLANE, tone=COPPER, radius=0, width=0)
    # Antipads: la vía de señal no toca ningún plano y la del condensador a L3 no toca L2.
    for x, y in ((VIA_X, L2), (VIA_X, L3), (CAP_X[1], L2)):
        c.rect(x - 12, y, 24, PLANE, tone=DIELECTRIC, radius=0, width=0)
    for y, name in (
        (L1, "L1 señal"),
        (L2 + 3, "L2 masa"),
        (L3 + 3, "L3 alimentación"),
        (L4, "L4 señal"),
    ):
        c.text(LEFT - 10, y, name, NAME)


def signal(c: Canvas) -> None:
    c.rect(LEFT + 10, L1 - TRACE, VIA_X - LEFT - 6, TRACE, tone=COPPER, radius=0, width=0)
    c.rect(VIA_X - 4, L1 - TRACE, 8, L4 - L1 + 2 * TRACE, tone=COPPER, radius=0, width=0)
    c.rect(VIA_X, L4, RIGHT - VIA_X - 10, TRACE, tone=COPPER, radius=0, width=0)
    c.text(LEFT + 70, L1 - 22, "señal \N{RIGHTWARDS ARROW}", TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(RIGHT - 50, L4 + 24, "señal \N{RIGHTWARDS ARROW}", TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(VIA_X, L4 + 24, "vía de señal", SMALL)


def capacitor(c: Canvas) -> None:
    a, b = CAP_X
    c.rect(a - 10, L1 - 26, b - a + 20, 18, tone=PART, radius=3)
    c.text((a + b) / 2, L1 - 40, "100 nF: une L3 con L2", SMALL)
    c.rect(a - 3, L1 - 8, 6, L2 - L1 + 8, tone=COPPER, radius=0, width=0)
    c.rect(b - 3, L1 - 8, 6, L3 - L1 + 8, tone=COPPER, radius=0, width=0)


def return_path(c: Canvas) -> None:
    a, b = CAP_X
    y3 = L3 + PLANE + 7
    c.arrow([(RIGHT - 20, y3), (b + 8, y3), (b + 8, L1 - 4)], color=BLUE)
    c.arrow([(a - 8, L1 - 4), (a - 8, L2 - 7), (LEFT + 20, L2 - 7)], color=BLUE)
    c.text(
        RIGHT,
        L4 + 46,
        "la vuelta de L4 va por L3, bajo la pista; salta a L2 por el condensador",
        TextStyle(anchor="end", size=SMALL_SIZE, color=BLUE),
    )
    c.text(
        LEFT + 20,
        L2 + 22,
        "la de L1 va por L2, bajo la pista",
        TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE),
    )


def draw() -> str:
    c = Canvas(640, 330)
    board(c)
    signal(c)
    capacitor(c)
    return_path(c)
    c.text(
        20,
        312,
        "si L2 y L3 fueran los dos masa, bastaría una vía de masa junto a la vía de señal",
        TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE),
    )
    return c.render()
