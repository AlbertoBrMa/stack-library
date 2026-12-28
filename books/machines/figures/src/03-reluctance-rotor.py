"""Capítulo 3: par de reluctancia: una barra de hierro entre dos polos se alinea con el campo."""

import math

from figures.mach_magnetic import COIL, CORE
from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, Point, TextStyle

CX, CY = 200.0, 240.0
THETA = math.radians(35)
FACE, BACK = 110.0, 210.0


def _polar(r: float, a: float) -> Point:
    """Punto a distancia r del eje, con el ángulo medido desde la vertical hacia la derecha."""
    return CX + r * math.sin(a), CY - r * math.cos(a)


def draw() -> str:
    c = Canvas(620, 470)
    for sign in (-1, 1):
        top = CY - BACK if sign < 0 else CY + FACE
        c.rect(CX - 40, top, 80, BACK - FACE, tone=CORE, radius=2)
        for x in (CX - 62, CX + 42):
            c.rect(x, top + 20, 20, 60, tone=COIL, radius=2)
    ux, uy = math.sin(THETA), -math.cos(THETA)
    vx, vy = math.cos(THETA), math.sin(THETA)
    half_l, half_w = 98.0, 18.0
    pts = [(CX + ux * half_l + vx * half_w, CY + uy * half_l + vy * half_w),
           (CX + ux * half_l - vx * half_w, CY + uy * half_l - vy * half_w),
           (CX - ux * half_l - vx * half_w, CY - uy * half_l - vy * half_w),
           (CX - ux * half_l + vx * half_w, CY - uy * half_l + vy * half_w)]
    c.polygon(pts, fill=CORE.fill, stroke=CORE.stroke)
    c.circle(CX, CY, 5, fill=BG, stroke=INK)
    c.line([(CX, CY - BACK - 10), (CX, CY + BACK + 10)], color=MUTE, width=THIN, dashed=True)
    c.text(CX + 8, CY + BACK + 4, "eje de los polos", TextStyle(anchor="start", size=SMALL_SIZE,
                                                               color=MUTE))
    c.line([_polar(-75, THETA), _polar(75, THETA)], color=BLUE, width=THIN)
    c.line([_polar(60, THETA * k / 12) for k in range(13)], color=BLUE, width=THIN)
    c.text(*_polar(48, THETA / 2), "θ", TextStyle(color=BLUE))
    c.arrow([_polar(122, THETA * k / 12) for k in range(12, 7, -1)], color=YEL, width=2.5)
    c.text(*_polar(140, THETA * 0.95), "T", TextStyle(anchor="start", color=YEL))
    style = TextStyle(anchor="start")
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(360, 150, "rotor de hierro sin bobina ni imán", style)
    c.text(360, 195, "L(θ) máxima con θ = 0 y 180°", small)
    c.text(360, 215, "L(θ) mínima con θ = 90°", small)
    c.text(360, 255, "T = ½·i²·dL/dθ", style)
    c.text(360, 280, "empuja hacia la posición", small)
    c.text(360, 298, "de mínima reluctancia", small)
    return c.render()
