"""Capítulo 9: transformador de intensidad con el conductor como primario de una espira."""

import math

from figures.style import BLUE, BLUE_BG, INK, MUTE, PLAIN, SMALL_SIZE, WARM, YEL
from figures.svg import Canvas, TextStyle

CX, CY = 190.0, 130.0
R_MID, THICK = 75.0, 36.0


def ring(c: Canvas) -> None:
    """Núcleo toroidal visto de frente: un anillo grueso."""
    d = (f"M {CX - R_MID} {CY} A {R_MID} {R_MID} 0 1 0 {CX + R_MID} {CY} "
         f"A {R_MID} {R_MID} 0 1 0 {CX - R_MID} {CY}")
    c.path(d, stroke=BLUE, width=THICK + 3)
    c.path(d, stroke=BLUE_BG, width=THICK)


def draw() -> str:
    c = Canvas(640, 290)
    ring(c)
    # Secundario: espiras radiales sobre el lado derecho del anillo.
    for k in range(-5, 6):
        a = math.radians(k * 9)
        r0, r1 = R_MID - THICK / 2 - 4, R_MID + THICK / 2 + 4
        c.line([(CX + r0 * math.cos(a), CY + r0 * math.sin(a)),
                (CX + r1 * math.cos(a), CY + r1 * math.sin(a))], color=YEL, width=2)
    # Conductor primario: sale del papel (punto dentro de un círculo).
    c.circle(CX, CY, 16, fill=PLAIN.fill, stroke=INK)
    c.circle(CX, CY, 4, fill=INK)
    c.text(CX, CY + 130, "conductor de la línea: primario de 1 espira, I1",
           TextStyle(size=SMALL_SIZE, color=INK))
    c.text(CX + 125, CY - 70, "secundario, N2 espiras", TextStyle(anchor="start",
                                                                  size=SMALL_SIZE, color=YEL))
    # Hilos del secundario hacia la carga.
    top = (CX + R_MID + THICK / 2 + 4, CY - 20)
    low = (CX + R_MID + THICK / 2 + 4, CY + 20)
    c.line([top, (440, top[1]), (440, 70), (560, 70), (560, 100)])
    c.line([low, (440, low[1]), (440, 190), (560, 190), (560, 160)])
    c.rect(540, 100, 40, 60, tone=WARM)
    c.text(590, 130, "Zb", TextStyle(anchor="start", color=INK))
    c.text(500, 56, "I2 = I1 / N2 →", TextStyle(size=SMALL_SIZE, color=INK))
    c.text(500, 210, "amperímetro o relé", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.rect(330, 240, 300, 34, tone=WARM)
    c.text(480, 257, "nunca con el secundario abierto", TextStyle(color=INK, weight="600"))
    return c.render()
