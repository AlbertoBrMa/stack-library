"""Capítulo 1: corte de una máquina rotativa: estátor, entrehierro, rotor y devanados."""

import math

from figures.mach_magnetic import COIL, CORE
from figures.style import BG, INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

CX, CY = 200.0, 200.0
R_OUT, R_IN = 170.0, 100.0      # estátor
R_ROT, R_SHAFT = 92.0, 22.0     # rotor y eje
SLOTS = 12


def _slot(c: Canvas, angle: float, r0: float, r1: float, width: float, fill: str) -> None:
    ux, uy = math.cos(angle), math.sin(angle)
    vx, vy = -uy * width / 2, ux * width / 2
    pts = [(CX + ux * r0 + vx, CY + uy * r0 + vy), (CX + ux * r1 + vx, CY + uy * r1 + vy),
           (CX + ux * r1 - vx, CY + uy * r1 - vy), (CX + ux * r0 - vx, CY + uy * r0 - vy)]
    c.polygon(pts, fill=fill, stroke=INK)


def draw() -> str:
    c = Canvas(640, 400)
    c.circle(CX, CY, R_OUT, fill=CORE.fill, stroke=CORE.stroke)
    c.circle(CX, CY, R_IN, fill=BG, stroke=CORE.stroke)
    c.circle(CX, CY, R_ROT, fill=CORE.fill, stroke=CORE.stroke)
    c.circle(CX, CY, R_SHAFT, fill=BG, stroke=INK)
    for k in range(SLOTS):
        a = 2 * math.pi * k / SLOTS
        _slot(c, a, R_IN + 2, R_IN + 34, 16, COIL.fill)
        _slot(c, a + math.pi / SLOTS, R_ROT - 24, R_ROT - 4, 10, MUTE)
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    normal = TextStyle(anchor="start")
    notes = [
        ((CX + 130, CY - 75), (400, 60), "estátor: chapas de hierro apiladas"),
        ((CX + 118, CY - 40), (400, 120), "ranuras con el devanado del estátor"),
        ((CX + 96, CY + 8), (400, 180), "entrehierro: una ranura de aire fina"),
        ((CX + 60, CY + 50), (400, 240), "rotor: más chapas, con su devanado"),
        ((CX + 14, CY + 14), (400, 300), "eje"),
    ]
    for (x0, y0), (x1, y1), text in notes:
        c.line([(x0, y0), (x1 - 8, y1)], color=MUTE, width=THIN)
        c.circle(x0, y0, 2.5, fill=INK)
        c.text(x1, y1, text, normal)
    c.text(400, 350, "corte perpendicular al eje; no a escala", small)
    return c.render()
