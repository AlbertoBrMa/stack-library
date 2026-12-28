"""Capítulo 5: sección del conductor Cardinal, con su radio medio geométrico."""

import math

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, STROKE
from figures.svg import Canvas, TextStyle

SCALE = 9.0                     # px por mm
STRAND = 3.38                   # mm, diámetro de cada hilo
LAYERS = [(12, 6.76), (18, 10.14), (24, 13.52)]
OUTER = 15.21                   # mm
GMR = 12.32                     # mm
CX, CY = 190.0, 175.0
TURNED_LAYER = 18               # la capa de 18 hilos va girada medio hilo
NOTE = TextStyle(size=SMALL_SIZE, anchor="start", color=INK)


def strand(c: Canvas, x: float, y: float, *, steel: bool) -> None:
    c.circle(CX + x * SCALE, CY - y * SCALE, STRAND / 2 * SCALE,
             fill="none" if steel else BLUE_BG, stroke=MUTE if steel else BLUE)


def draw() -> str:
    c = Canvas(560, 350)
    strand(c, 0, 0, steel=True)
    for k in range(6):
        a = 2 * math.pi * k / 6
        strand(c, STRAND * math.cos(a), STRAND * math.sin(a), steel=True)
    for n, radius in LAYERS:
        turn = math.pi / n if n == TURNED_LAYER else 0.0
        for k in range(n):
            a = 2 * math.pi * k / n + turn
            strand(c, radius * math.cos(a), radius * math.sin(a), steel=False)
    c.circle(CX, CY, OUTER * SCALE, fill="none", stroke=INK)
    gmr_path = []
    for k in range(73):
        a = 2 * math.pi * k / 72
        gmr_path.append((CX + GMR * SCALE * math.cos(a), CY + GMR * SCALE * math.sin(a)))
    c.line(gmr_path, color=INK, dashed=True, width=STROKE)
    right = CX + OUTER * SCALE + 30
    c.line([(CX, CY), (CX + OUTER * SCALE * math.cos(-0.5), CY + OUTER * SCALE * math.sin(-0.5))],
           color=INK)
    rows = [
        ("7 hilos de acero (gris): el alma", MUTE),
        ("54 hilos de aluminio (azul):", BLUE),
        ("12 + 18 + 24, de 3,38 mm", BLUE),
        ("", INK),
        ("radio exterior: 15,21 mm", INK),
        ("RMG (discontinua): 12,32 mm", INK),
        ("= 0,81 veces el radio", INK),
    ]
    for i, (text, color) in enumerate(rows):
        if text:
            style = TextStyle(size=SMALL_SIZE, anchor="start", color=color)
            c.text(right, 70 + 26 * i, text, style)
    return c.render()
