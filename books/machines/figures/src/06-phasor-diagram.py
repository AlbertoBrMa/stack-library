"""Capítulo 6: diagrama fasorial con carga inductiva y el triángulo de Kapp (exagerado)."""

import cmath
import math

from figures.phasor import Phasor, PhasorFrame, draw_phasors, reference_axis, to_px
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

FI = math.acos(0.8)
RCC, XCC = 0.08, 0.39     # diez veces las del transformador de distribución, para que se vean
ORIGIN = (50.0, 160.0)
SCALE = 330.0


def at(c: Canvas, z: complex, text: str, color: str, anchor: str = "middle") -> None:
    """Rótulo en un punto del plano del diagrama."""
    x, y = to_px(ORIGIN, SCALE, z)
    c.text(x, y, text, TextStyle(anchor=anchor, color=color))


def draw() -> str:
    c = Canvas(640, 290)
    v2 = 1 + 0j
    i2 = cmath.rect(0.45, -FI)
    i_unit = cmath.rect(1, -FI)
    dr = RCC * i_unit
    dx = 1j * XCC * i_unit
    v1 = v2 + dr + dx
    reference_axis(c, ORIGIN, 560)
    draw_phasors(c, PhasorFrame(ORIGIN, SCALE), [
        Phasor(v2, "", color=INK),
        Phasor(i2, "I2'", color=YEL, label_angle=-60),
        Phasor(dr, "Rcc·I2'", tail=v2, color=MUTE, label_angle=-60),
        Phasor(dx, "", tail=v2 + dr, color=MUTE),
        Phasor(v1, "V1", color=BLUE, label_angle=90),
    ])
    at(c, 0.5 - 0.06j, "V2'", INK)
    at(c, v2 + dr + dx / 2 + 0.07, "jXcc·I2'", MUTE, anchor="start")
    # Arco del ángulo φ entre V2' y I2'.
    r = 60
    pts = [to_px(ORIGIN, 1, cmath.rect(r, -FI * k / 12)) for k in range(13)]
    c.line(pts, color=YEL)
    x, y = to_px(ORIGIN, 1, cmath.rect(r + 14, -FI / 2))
    c.text(x, y, "φ", TextStyle(anchor="start", color=YEL))
    c.text(420, 272, "caídas diez veces mayores que las reales",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
