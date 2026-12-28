"""Capítulo 2: dos nudos unidos por una reactancia y su diagrama fasorial."""

import cmath
import math

from figures import grid_oneline as one
from figures.phasor import Phasor, PhasorFrame, angle_arc, draw_phasors, reference_axis
from figures.style import BLUE, INK, MUTE, PLAIN, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

DELTA = math.radians(20)
X = 0.5
SCALE = 230.0                      # px por p.u.


def _circuit(c: Canvas) -> None:
    y = 110.0
    c.line([(30, y - 40), (30, y + 40)], width=one.BUS_WIDTH)
    c.line([(250, y - 40), (250, y + 40)], width=one.BUS_WIDTH)
    c.text(30, y - 56, "nudo 1", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(30, y + 58, "V1∠δ1")
    c.text(250, y - 56, "nudo 2", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(250, y + 58, "V2∠δ2")
    c.line([(30, y), (110, y)])
    c.line([(170, y), (250, y)])
    c.rect(110, y - 12, 60, 24, tone=PLAIN, radius=3)
    c.text(140, y, "jX")
    c.arrow([(44, y - 22), (100, y - 22)], color=BLUE)
    c.text(72, y - 36, "S12 = P12 + jQ12", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                     anchor="start"))


def draw() -> str:
    c = Canvas(660, 250)
    _circuit(c)
    v1 = cmath.rect(1.0, DELTA)
    v2 = 1.0 + 0j
    i = (v1 - v2) / (1j * X)
    frame = PhasorFrame((340.0, 200.0), SCALE)
    reference_axis(c, frame.origin, 300)
    draw_phasors(c, frame, [
        Phasor(v2, "V2", color=INK, label_angle=-90),
        Phasor(v1, "V1", color=INK, label_angle=150),
        Phasor(v1 - v2, "jX·I", tail=v2, color=YEL, label_at=(28, 0)),
        Phasor(i * 0.5, "I", color=BLUE, label_at=(0, 14)),
    ])
    angle_arc(c, frame, 110, 0, DELTA, "δ")
    return c.render()
