"""Capítulo 23: una pista cortada puenteada con hilo y un pad arrancado sustituido por un hilo."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, MUTED, SMALL_SIZE, WARM, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

LAMINADO = Tone(YEL_BG, YEL)
COBRE = Tone(BLUE_BG, BLUE)
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
TITLE = TextStyle(anchor="start", weight="600")


def placa(c: Canvas, y: float) -> None:
    c.rect(30, y, 620, 34, tone=LAMINADO, radius=2)
    c.text(40, y + 22, "laminado FR-4", TextStyle(size=SMALL_SIZE, color=YEL, anchor="start"))


def mascara(c: Canvas, x: float, w: float, y: float) -> None:
    c.rect(x, y - 6, w, 6, tone=MUTED, radius=1)


def pista_cortada(c: Canvas) -> None:
    c.text(30, 24, "Pista cortada: máscara raspada, estañado y un hilo encima", TITLE)
    y = 110.0
    placa(c, y)
    c.rect(60, y - 8, 230, 8, tone=COBRE, radius=1)
    c.rect(330, y - 8, 290, 8, tone=COBRE, radius=1)
    mascara(c, 60, 150, y - 8)
    mascara(c, 410, 210, y - 8)
    c.text(318, y + 46, "corte", TextStyle(size=SMALL_SIZE, color=INK, anchor="start"))
    c.line([(310, y + 42), (310, y - 4)], color=INK)
    for x in (210, 330):
        c.rect(x, y - 13, 80, 5, tone=WARM, radius=2)
    c.path(f"M 220 {y - 13} C 250 {y - 40} 370 {y - 40} 400 {y - 13}", stroke=BLUE, width=3)
    c.circle(310, y - 30, 7, fill=MUTE)
    c.text(420, y - 78, "hilo de cobre de 0,2 mm", NOTE)
    c.text(420, y - 62, "gota de pegamento que lo sujeta", NOTE)
    c.text(60, y - 30, "máscara", NOTE)
    c.text(420, y - 30, "estaño sobre el cobre raspado", NOTE)


def pad_arrancado(c: Canvas) -> None:
    top = 190.0
    c.text(30, top, "Pad arrancado: el terminal, con un hilo hasta la vía más cercana", TITLE)
    y = top + 130
    placa(c, y)
    c.rect(70, y - 8, 120, 8, tone=COBRE, radius=1)
    mascara(c, 70, 120, y - 8)
    c.rect(230, y - 3, 70, 3, tone=MUTED, radius=1)
    c.text(230, y + 52, "aquí estaba el pad", NOTE)
    c.line([(265, y + 42), (265, y + 2)], color=MUTE)
    c.rect(250, y - 44, 150, 28, tone=Tone(BLUE_BG, INK), radius=3)
    c.text(325, y - 30, "componente", TextStyle(size=SMALL_SIZE))
    c.rect(310, y - 16, 60, 14, tone=MUTED, radius=2)
    c.text(380, y - 4, "gota de pegamento", NOTE)
    c.rect(236, y - 40, 14, 20, tone=COBRE, radius=2)
    c.rect(520, y - 8, 60, 8, tone=COBRE, radius=1)
    c.rect(540, y - 8, 20, 42, tone=COBRE, radius=1)
    c.text(500, y + 52, "vía de la misma red", NOTE)
    c.path(f"M 238 {y - 30} C 200 {y - 70} 520 {y - 80} 548 {y - 10}", stroke=BLUE, width=2.5)
    c.text(360, y - 84, "hilo esmaltado, soldado al terminal y al anillo raspado", NOTE)


def draw() -> str:
    c = Canvas(680, 390)
    pista_cortada(c)
    pad_arrancado(c)
    return c.render()
