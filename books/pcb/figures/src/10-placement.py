"""Capítulo 10: el mismo condensador de desacoplo con un lazo de montaje grande y uno pequeño."""

from figures.style import BLUE, BLUE_BG, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

W = 640
VIEW = 220
TRACE = 4.0
PART = Tone("var(--bg, #faf8f4)", "var(--ink, #1c1f24)")
PAD = Tone(YEL, YEL)
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def chip(c: Canvas, top: float) -> None:
    c.rect(380, top + 50, 150, 130, tone=PART, radius=4)
    c.text(455, top + 115, "chip", TextStyle(weight="600"))
    for y, name in ((top + 80, "VCC"), (top + 110, "GND")):
        c.rect(360, y - 5, 20, 10, tone=PAD, radius=1)
        c.text(392, y, name, TextStyle(anchor="start", size=SMALL_SIZE))


def via(c: Canvas, x: float, y: float, name: str) -> None:
    c.circle(x, y, 7, fill=YEL)
    c.circle(x, y, 3, fill="var(--bg, #faf8f4)")
    c.text(x, y + 18, name, SMALL)


def bad(c: Canvas, top: float) -> None:
    c.text(
        20,
        top + 14,
        "Mal: lejos, colgado de un ramal, vías al final de pistas",
        TextStyle(anchor="start", weight="600"),
    )
    c.polygon(
        [
            (180, top + 80),
            (360, top + 80),
            (360, top + 110),
            (180, top + 170),
            (130, top + 170),
            (130, top + 100),
        ],
        fill=BLUE_BG,
    )
    chip(c, top)
    c.line([(60, top + 80), (360, top + 80)], color=YEL, width=TRACE)
    c.text(60, top + 66, "alimentación", TextStyle(anchor="start", size=SMALL_SIZE, color=YEL))
    c.line([(180, top + 80), (180, top + 112)], color=YEL, width=TRACE)
    c.rect(168, top + 112, 24, 14, tone=PAD, radius=1)
    c.rect(170, top + 126, 20, 16, tone=PART, radius=1)
    c.rect(168, top + 142, 24, 14, tone=PAD, radius=1)
    c.text(210, top + 134, "100 nF", TextStyle(anchor="start", size=SMALL_SIZE))
    c.line([(180, top + 156), (180, top + 170), (130, top + 170)], color=YEL, width=TRACE)
    via(c, 130, top + 170, "masa")
    c.line([(360, top + 110), (300, top + 110), (300, top + 160)], color=YEL, width=TRACE)
    via(c, 300, top + 160, "masa")
    c.text(240, top + 205, "lazo de montaje grande", TextStyle(size=SMALL_SIZE, color=BLUE))


def good(c: Canvas, top: float) -> None:
    c.text(
        20,
        top + 14,
        "Bien: pegado a VCC y GND, vías en las almohadillas",
        TextStyle(anchor="start", weight="600"),
    )
    c.polygon([(320, top + 72), (360, top + 72), (360, top + 118), (320, top + 118)], fill=BLUE_BG)
    chip(c, top)
    c.line([(60, top + 80), (318, top + 80)], color=YEL, width=TRACE)
    c.text(60, top + 66, "alimentación", TextStyle(anchor="start", size=SMALL_SIZE, color=YEL))
    c.rect(318, top + 73, 14, 14, tone=PAD, radius=1)
    c.rect(318, top + 103, 14, 14, tone=PAD, radius=1)
    c.rect(320, top + 87, 10, 16, tone=PART, radius=1)
    c.line([(332, top + 80), (360, top + 80)], color=YEL, width=TRACE)
    c.line([(332, top + 110), (360, top + 110)], color=YEL, width=TRACE)
    via(c, 306, top + 110, "masa")
    c.text(250, top + 96, "100 nF", TextStyle(size=SMALL_SIZE))
    c.text(
        200,
        top + 160,
        "la corriente pasa por el condensador camino del chip;",
        TextStyle(size=SMALL_SIZE, color=BLUE),
    )
    c.text(200, top + 176, "lazo de montaje mínimo", TextStyle(size=SMALL_SIZE, color=BLUE))


def draw() -> str:
    c = Canvas(W, 2 * VIEW)
    bad(c, 0)
    c.line([(20, VIEW - 4), (W - 20, VIEW - 4)], color=MUTE, width=THIN, dashed=True)
    good(c, VIEW)
    return c.render()
