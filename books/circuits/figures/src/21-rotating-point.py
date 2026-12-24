"""Capítulo 21: la senoide como sombra de un punto que gira (radio A, ángulo ωt + φ)."""

import math

from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

CX = 170
CY = 170
RADIUS = 110
ANGLE = math.radians(40)
NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    c = Canvas(560, 330)
    c.arrow([(CX - RADIUS - 40, CY), (CX + RADIUS + 60, CY)], color=INK)
    c.arrow([(CX, CY + RADIUS + 30), (CX, CY - RADIUS - 40)], color=INK)
    c.text(CX + RADIUS + 66, CY, "eje horizontal", TextStyle(anchor="start"))
    c.text(CX + 8, CY - RADIUS - 34, "eje vertical", TextStyle(anchor="start"))
    c.circle(CX, CY, RADIUS, fill="none", stroke=MUTE)
    px = CX + RADIUS * math.cos(ANGLE)
    py = CY - RADIUS * math.sin(ANGLE)
    c.line([(CX, CY), (px, py)], color=BLUE, width=2)
    c.circle(px, py, 5, fill=BLUE)
    arc_r = 32
    ax = CX + arc_r * math.cos(ANGLE)
    ay = CY - arc_r * math.sin(ANGLE)
    c.path(f"M {CX + arc_r} {CY} A {arc_r} {arc_r} 0 0 0 {ax:.2f} {ay:.2f}", stroke=BLUE)
    c.text(CX + 44, CY - 13, "ωt + φ", TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))
    c.text((CX + px) / 2 - 10, (CY + py) / 2 - 12, "A", TextStyle(color=BLUE, weight="bold"))
    c.text(px + 12, py - 14, "punto que gira", TextStyle(anchor="start"))
    c.line([(px, py + 6), (px, CY)], color=MUTE, dashed=True)
    c.circle(px, CY, 5, fill=INK)
    c.arrow([(px, CY + 64), (px, CY + 12)], color=MUTE)
    c.text(px + 8, CY + 70, "la sombra: A · cos(ωt + φ)", TextStyle(anchor="start"))
    c.text(px + 8, CY + 90, "(la posición horizontal del punto)", NOTE)
    return c.render()
