"""Capítulo 8: el índice horario del Dyn11 como dos esferas de reloj."""

import cmath
import math

from figures.phasor import Phasor, PhasorFrame, draw_phasors, to_px
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

R = 110.0      # radio de la esfera, px
UP = 1j        # las 12 del reloj


def rot(z: complex, degrees: float) -> complex:
    return z * cmath.rect(1, math.radians(degrees))


def face(c: Canvas, center: tuple[float, float], title: str) -> None:
    c.circle(*center, R, fill="none", stroke=MUTE)
    for hour in range(12):
        z = rot(UP, -30 * hour)
        x0, y0 = to_px(center, R - 8, z)
        x1, y1 = to_px(center, R, z)
        c.line([(x0, y0), (x1, y1)], color=MUTE)
    for hour in (12, 11, 1):
        x, y = to_px(center, R + 14, rot(UP, -30 * (hour % 12)))
        c.text(x, y, str(hour), TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(center[0], center[1] + R + 34, title, TextStyle(color=INK))


def draw() -> str:
    c = Canvas(660, 340)
    left, right = (170.0, 150.0), (490.0, 150.0)
    face(c, left, "alta, en triángulo")
    face(c, right, "baja, en estrella")
    va, vb, vc = (rot(UP, -120 * k) * 0.66 for k in range(3))
    vab = (va - vb) / math.sqrt(3) * 0.95
    draw_phasors(c, PhasorFrame(left, R), [
        Phasor(va, "VA", color=INK, label_angle=60),
        Phasor(vb, "VB", color=INK),
        Phasor(vc, "VC", color=INK),
        Phasor(vab, "VAB", color=YEL, dashed=True, label_angle=150),
    ])
    a = rot(UP, 30) * 0.66
    draw_phasors(c, PhasorFrame(right, R), [
        Phasor(a, "Va", color=BLUE, label_angle=150),
        Phasor(rot(a, -120), "Vb", color=BLUE),
        Phasor(rot(a, 120), "Vc", color=BLUE),
        Phasor(UP * 0.66, "", color=MUTE, dashed=True),
    ])
    x, y = to_px(right, R * 0.55, rot(UP, 15))
    c.text(x, y - 4, "30°", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
