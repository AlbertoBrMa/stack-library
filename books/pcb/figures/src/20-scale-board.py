"""Capítulo 20: la placa de la báscula con una zona analógica y una digital sobre un solo plano."""

from figures.pcb_emc import board_outline, copper, part
from figures.style import BLUE, BLUE_BG, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

X0, Y0, BW, BH = 30, 50, 580, 300
FRONTIER = 300
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def zones(c: Canvas) -> None:
    c.rect(X0, Y0, BW, BH, tone=Tone(BLUE_BG, BLUE_BG), radius=8, width=0)
    board_outline(c, X0, Y0, BW, BH, "Un solo plano de masa, dos zonas")
    c.line([(FRONTIER, Y0 + 6), (FRONTIER, Y0 + BH - 6)], color=MUTE, width=THIN, dashed=True)
    c.text((X0 + FRONTIER) / 2, Y0 + 18, "zona analógica", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                                      weight="600"))
    c.text((FRONTIER + X0 + BW) / 2, Y0 + 18, "zona digital", TextStyle(size=SMALL_SIZE,
                                                                       color=BLUE, weight="600"))
    note = "el plano no está cortado: la frontera solo es una regla de colocación"
    c.text(320, Y0 + BH + 18, note, SMALL)


def analog(c: Canvas) -> None:
    part(c, X0 + 6, 150, 40, 90, "J2")
    c.text(X0 + 26, 254, "célula", SMALL)
    part(c, 90, 100, 60, 44, "U3")
    part(c, 90, 250, 60, 44, "U4")
    part(c, 180, 100, 44, 30, "RV1")
    part(c, 180, 250, 70, 30, "R11/R12")
    part(c, 190, 150, 60, 30, "R13 C13")
    star = (FRONTIER - 14, 200)
    c.circle(*star, 7, fill=YEL)
    for src in ((76, 195), (202, 130), (215, 250), (250, 180)):
        c.line([src, star], color=YEL, width=THIN)
    c.text(star[0] - 4, 314, "GND 21: masas del puente, trimmer,", TextStyle(
        anchor="end", size=SMALL_SIZE, color=MUTE))
    c.text(star[0] - 4, 330, "divisor y C13, juntas", TextStyle(anchor="end", size=SMALL_SIZE,
                                                                   color=MUTE))


def digital(c: Canvas) -> None:
    part(c, FRONTIER - 6, 160, 80, 80, "U1")
    c.text(FRONTIER + 34, 148, "ATmega328P", SMALL)
    part(c, 540, 170, 64, 60, "J1")
    c.text(572, 244, "USB-C", SMALL)
    part(c, 440, 100, 70, 44, "U2")
    part(c, 400, 260, 40, 24, "Y1")
    part(c, 470, 280, 36, 24, "D1")
    for pts in (
        [(510, 122), (540, 190)],
        [(440, 122), (374, 170)],
        [(400, 272), (374, 230)],
        [(470, 292), (374, 236)],
    ):
        copper(c, pts, color=MUTE)
    for pts in ([(530, 214), (470, 230), (390, 250)], [(450, 150), (500, 180), (530, 200)]):
        c.arrow(pts, color=BLUE, width=THIN, dashed=True)
    c.text(470, 330, "los retornos digitales se quedan aquí", TextStyle(size=SMALL_SIZE,
                                                                         color=BLUE))


def draw() -> str:
    c = Canvas(640, 390)
    zones(c)
    analog(c)
    digital(c)
    return c.render()
