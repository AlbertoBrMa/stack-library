"""Capítulo 2: la ley de Ampère: dos caminos cerrados alrededor de un cable con corriente."""

import math

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

CX, CY = 180.0, 170.0
R = 90.0


def draw() -> str:
    c = Canvas(640, 350)
    # El cable, visto de frente: la corriente sale del papel.
    c.circle(CX, CY, 10, fill="none", stroke=INK)
    c.circle(CX, CY, 2.5, fill=INK)
    c.text(CX + 16, CY + 16, "I", TextStyle(anchor="start"))
    # Camino circular, con H tangente y del mismo tamaño en todos sus puntos.
    c.circle(CX, CY, R, fill="none", stroke=BLUE)
    for k in range(8):
        a = 2 * math.pi * k / 8
        x, y = CX + R * math.cos(a), CY - R * math.sin(a)
        tx, ty = -math.sin(a), -math.cos(a)
        c.arrow([(x - 26 * tx, y - 26 * ty), (x + 26 * tx, y + 26 * ty)], color=INK)
    c.text(CX, CY + R + 28, "círculo de radio r: H·2πr = I", TextStyle(color=BLUE))
    # Camino cuadrado descentrado: H cambia de tamaño y de ángulo, la suma no.
    x0, y0, side = 330.0, 40.0, 240.0
    c.line([(x0, y0), (x0 + side, y0), (x0 + side, y0 + side), (x0, y0 + side), (x0, y0)],
           color=YEL)
    wx, wy = x0 + 70, y0 + 150
    c.circle(wx, wy, 10, fill="none", stroke=INK)
    c.circle(wx, wy, 2.5, fill=INK)
    c.text(wx + 16, wy + 16, "I", TextStyle(anchor="start"))
    for px, py in ((x0 + side / 2, y0), (x0 + side, y0 + side / 2),
                   (x0 + side / 2, y0 + side), (x0, y0 + side / 2)):
        dx, dy = px - wx, py - wy
        d = math.hypot(dx, dy)
        h = 6500 / d       # longitud de la flecha proporcional a 1/d
        tx, ty = -dy / d, dx / d
        c.arrow([(px, py), (px - h * tx, py - h * ty)], color=INK)
    c.text(x0 + side / 2, y0 + side + 28, "cuadrado: la suma de H·dl también da I",
           TextStyle(color=YEL))
    c.text(320, 340, "flechas negras: H en cada punto (crece al acercarse al cable)",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
