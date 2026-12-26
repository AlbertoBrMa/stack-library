"""Capítulo 19: corte de una placa bajo un QFN con almohadilla expuesta y vías térmicas."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

W, H = 640, 330
TOP_CU, FR4_TOP, FR4_BOT = 150, 158, 238
BOT_CU = 246
VIAS = [230, 270, 310, 350, 390]
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def board(c: Canvas) -> None:
    c.rect(40, FR4_TOP, 560, FR4_BOT - FR4_TOP, tone=Tone(YEL_BG, MUTE), radius=0, width=THIN)
    c.rect(100, TOP_CU, 440, FR4_TOP - TOP_CU, tone=Tone(YEL, YEL), radius=0, width=THIN)
    c.rect(40, FR4_BOT, 560, BOT_CU - FR4_BOT, tone=Tone(YEL, YEL), radius=0, width=THIN)
    for x in VIAS:
        c.rect(x - 6, TOP_CU, 3, BOT_CU - TOP_CU, tone=Tone(YEL, YEL), radius=0, width=0)
        c.rect(x + 3, TOP_CU, 3, BOT_CU - TOP_CU, tone=Tone(YEL, YEL), radius=0, width=0)
    c.text(52, (FR4_TOP + FR4_BOT) / 2, "FR-4", TextStyle(anchor="start", size=SMALL_SIZE,
                                                          color=MUTE))
    c.text(548, TOP_CU + 4, "cobre de arriba", TextStyle(anchor="start", size=SMALL_SIZE,
                                                          color=MUTE))
    c.text(320, BOT_CU + 16, "plano de cobre de la cara de abajo", SMALL)


def chip(c: Canvas) -> None:
    c.rect(200, 92, 240, 50, tone=Tone("var(--bg, #faf8f4)", INK), radius=4)
    c.rect(270, 104, 100, 14, tone=Tone(MUTE, MUTE), radius=2, width=0)
    c.text(320, 78, "QFN: silicio sobre la almohadilla expuesta", TextStyle(size=SMALL_SIZE))
    c.rect(214, 142, 212, 8, tone=Tone(MUTE, INK), radius=0, width=THIN)


def heat(c: Canvas) -> None:
    c.arrow([(320, 120), (320, 146)], color=BLUE)
    for x0, x1 in ((240, 130), (400, 510)):
        c.arrow([(x0, TOP_CU + 4), (x1, TOP_CU + 4)], color=BLUE, width=THIN)
    for x in VIAS:
        c.arrow([(x, TOP_CU + 14), (x, FR4_BOT - 4)], color=BLUE, width=THIN)
    for x0, x1 in ((230, 90), (390, 560)):
        c.arrow([(x0, BOT_CU - 4), (x1, BOT_CU - 4)], color=BLUE, width=THIN)
    c.arrow([(470, TOP_CU + 14), (470, FR4_BOT - 6)], color=MUTE, width=THIN, dashed=True)
    c.text(478, 200, "sin vías: poco calor", TextStyle(anchor="start", size=SMALL_SIZE,
                                                       color=MUTE))
    for x in (130, 510):
        for y0, y1 in ((TOP_CU - 6, TOP_CU - 40), (BOT_CU + 26, BOT_CU + 60)):
            c.path(f"M {x} {y0} q 6 {(y1 - y0) / 4} 0 {(y1 - y0) / 2} q -6 {(y1 - y0) / 4} 0 "
                   f"{(y1 - y0) / 2}", stroke=MUTE, width=THIN)
    c.text(130, 100, "al aire", SMALL)
    c.text(320, 290, "las paredes de cobre de las vías llevan el calor a la otra cara",
           TextStyle(size=SMALL_SIZE, color=BLUE))


def draw() -> str:
    c = Canvas(W, H)
    board(c)
    chip(c)
    heat(c)
    return c.render()
