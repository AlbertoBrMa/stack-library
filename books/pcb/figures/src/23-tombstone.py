"""Capítulo 23: un chip bien soldado y una lápida."""

import math

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, Point, TextStyle

TITLE = TextStyle(anchor="start", weight="600")
NOTE = TextStyle(size=SMALL_SIZE, color=INK, anchor="start")
BODY = Tone(BG, INK)
CAP = 14.0     # largo de cada terminal metálico, en px


def rotate(p: Point, pivot: Point, angle: float) -> Point:
    s, co = math.sin(angle), math.cos(angle)
    dx, dy = p[0] - pivot[0], p[1] - pivot[1]
    return (pivot[0] + dx * co + dy * s, pivot[1] - dx * s + dy * co)


def chip(c: Canvas, corners: list[Point]) -> None:
    """Cuerpo del chip (cuatro esquinas: abajo-izq., abajo-der., arriba-der., arriba-izq.)."""
    c.polygon(corners, fill=BG, stroke=INK)
    bl, br, tr, tl = corners
    for a, b, d, e in ((bl, tl, br, tr), (br, tr, bl, tl)):
        f = CAP / math.dist(a, d)
        a2 = (a[0] + (d[0] - a[0]) * f, a[1] + (d[1] - a[1]) * f)
        b2 = (b[0] + (e[0] - b[0]) * f, b[1] + (e[1] - b[1]) * f)
        c.polygon([a, a2, b2, b], fill=MUTE, stroke=INK)


def pads(c: Canvas, x0: float, y: float) -> None:
    c.rect(x0 - 70, y + 8, 300, 20, tone=Tone(BG, MUTE), radius=0, width=THIN)
    for x in (x0 - 40, x0 + 130):
        c.rect(x, y, 70, 8, tone=Tone(YEL, YEL), radius=0, width=0)


def draw() -> str:
    c = Canvas(700, 350)
    base = 210.0
    # Bien: dos meniscos que tiran por igual.
    c.text(20, 22, "Los dos extremos funden a la vez", TITLE)
    x0 = 90.0
    pads(c, x0, base)
    chip(c, [(x0, base - 6), (x0 + 160, base - 6), (x0 + 160, base - 46), (x0, base - 46)])
    for foot, side in ((x0, -1), (x0 + 160, 1)):
        c.polygon([(foot, base - 30), (foot, base), (foot + side * 28, base)], fill=YEL_BG,
                  stroke=YEL)
        c.arrow([(foot + side * 10, base - 14), (foot + side * 34, base - 2)], color=BLUE)
    c.text(x0 + 80, base + 50, "fuerzas iguales: el chip se autocentra",
           TextStyle(size=SMALL_SIZE, color=INK))
    # Lápida: el extremo izquierdo ha fundido; su menisco hace girar el chip sobre él.
    c.text(380, 22, "Un extremo funde antes: lápida", TITLE)
    x1 = 440.0
    pads(c, x1, base)
    pivot = (x1, base - 6)
    angle = math.radians(50)
    corners = [rotate(p, pivot, angle) for p in
               [pivot, (x1 + 160, base - 6), (x1 + 160, base - 46), (x1, base - 46)]]
    chip(c, corners)
    face = ((pivot[0] + corners[3][0]) / 2, (pivot[1] + corners[3][1]) / 2)
    c.polygon([pivot, face, (x1 - 34, base)], fill=YEL_BG, stroke=YEL)
    c.arrow([face, (face[0] - 26, face[1] + 22)], color=BLUE)
    c.text(x1 - 36, base - 44, "menisco fundido", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                           anchor="end"))
    c.rect(x1 + 135, base - 6, 50, 6, tone=Tone(MUTE, MUTE), radius=0, width=0)
    c.text(x1 + 160, base + 44, "pasta aún sólida: solo pega",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    tip = corners[1]
    c.arrow([(tip[0] + 14, tip[1] + 30), (tip[0] + 22, tip[1] + 2)], color=INK)
    c.text(tip[0] + 30, tip[1] + 20, "se levanta", TextStyle(size=SMALL_SIZE, color=INK,
                                                            anchor="start"))
    c.text(20, base + 90, "El peso crece con el cubo del tamaño y la tensión superficial con el "
           "cuadrado:", NOTE)
    c.text(20, base + 108, "cuanto más pequeño el chip, más manda el desequilibrio entre "
           "los dos meniscos.", NOTE)
    return c.render()
