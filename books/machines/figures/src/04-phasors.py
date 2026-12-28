"""Capítulo 4: tensiones de fase y de línea de un sistema trifásico equilibrado de 230/400 V."""

import cmath
import math

from figures.phasor import Phasor, PhasorFrame, draw_phasors
from figures.style import BLUE, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

SCALE = 0.5      # píxeles por voltio


def draw() -> str:
    c = Canvas(520, 330)
    origin = (250.0, 160.0)
    va = cmath.rect(230, 0)
    vb = cmath.rect(230, math.radians(-120))
    vc = cmath.rect(230, math.radians(120))
    items = [
        Phasor(va, "Va", color=BLUE, label_angle=60),
        Phasor(vb, "Vb", color=BLUE, label_angle=180),
        Phasor(vc, "Vc", color=BLUE, label_angle=180),
        Phasor(va - vb, "Uab", tail=vb, color=YEL, label_angle=-60),
        Phasor(vb - vc, "Ubc", tail=vc, color=YEL, label_angle=-60),
        Phasor(vc - va, "Uca", tail=va, color=YEL, label_angle=60),
    ]
    draw_phasors(c, PhasorFrame(origin, SCALE), items)
    c.text(20, 315, "fase (azul): 230 V; línea (amarillo): 230·√3 ≈ 398 V, adelantada 30°",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    c.text(origin[0] - 8, origin[1] + 14, "N", TextStyle(anchor="end"))
    return c.render()
