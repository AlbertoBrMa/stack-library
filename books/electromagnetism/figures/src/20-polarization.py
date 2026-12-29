"""Capítulo 20: lo que dibuja la punta de E en un plano fijo (lineal, circular y elíptica)."""

import cmath
import math

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, Point, TextStyle

PANEL_W = 225.0
CENTER_Y = 140.0
RADIUS = 72.0                 # px de un campo de módulo 1
SAMPLES = 240
QUARTERS = 4
MIN_ARROW = 4.0           # px: un E nulo en ese instante no lleva flecha
LINEAR_TOL = 1e-9         # Ex y Ey en fase: la punta va y viene, no gira
ELLIPSE_EY = 0.5 * cmath.exp(-1j * math.pi / 4)
CASES: list[tuple[str, complex, complex, str]] = [
    ("lineal a 45°", 1, 1, "Ex = 1, Ey = 1"),
    ("circular a derechas", 1, -1j, "Ex = 1, Ey = \u2212j"),
    ("elíptica a derechas", 1, ELLIPSE_EY, "Ex = 1, Ey = 0,5∠\u221245°"),
]


def tip(center: Point, ex: complex, ey: complex, phase: float) -> Point:
    turn = cmath.exp(1j * phase)
    return (center[0] + RADIUS * (ex * turn).real, center[1] - RADIUS * (ey * turn).real)


def frame(c: Canvas, center: Point) -> None:
    cx, cy = center
    reach = RADIUS * 1.35
    c.arrow([(cx - reach, cy), (cx + reach, cy)], color=MUTE, width=THIN)
    c.arrow([(cx, cy + reach), (cx, cy - reach)], color=MUTE, width=THIN)
    c.text(cx + reach + 8, cy, "x", TextStyle(color=MUTE, anchor="start"))
    c.text(cx + 10, cy - reach + 2, "y", TextStyle(color=MUTE, anchor="start"))
    c.circle(cx, cy, 3, fill=INK)


def panel(c: Canvas, center: Point, ex: complex, ey: complex) -> None:
    path = [tip(center, ex, ey, 2 * math.pi * k / SAMPLES) for k in range(SAMPLES + 1)]
    c.line(path, color=BLUE)
    for q in range(QUARTERS):
        end = tip(center, ex, ey, q * math.pi / 2)
        if math.dist(center, end) > MIN_ARROW:
            c.arrow([center, end], color=YEL)
    linear = abs((ex * ey.conjugate()).imag) < LINEAR_TOL
    if not linear:
        k = SAMPLES // 8
        c.arrow([path[k - 1], path[k]], color=BLUE)


def draw() -> str:
    c = Canvas(675, 290)
    for n, (title, ex, ey, caption) in enumerate(CASES):
        center = (PANEL_W * n + PANEL_W / 2, CENTER_Y)
        frame(c, center)
        panel(c, center, ex, ey)
        c.text(center[0], 256, title, TextStyle(color=INK))
        c.text(center[0], 276, caption, TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(8, 14, "la onda sale del papel, hacia ti; en amarillo, E cada cuarto de periodo",
           TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    return c.render()
