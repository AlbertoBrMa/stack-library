"""Capítulo 17: diagrama fasorial del alternador de ejemplo en su punto nominal."""

import cmath
import math

from figures.phasor import Phasor, PhasorFrame, angle_arc, draw_phasors
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

V = 1.0
XS = 2.0
P, Q = 0.85, 0.85 * math.tan(math.acos(0.85))
CURRENT = complex(P, -Q) / V
E = V + 1j * XS * CURRENT


def draw() -> str:
    c = Canvas(400, 340)
    frame = PhasorFrame((50, 245), 125)
    c.line([frame.px(-0.1), frame.px(2.6)], color=MUTE, dashed=True)
    draw_phasors(c, frame, [
        Phasor(V + 0j, "V", color=INK, label_at=(42, 12)),
        Phasor(CURRENT, "I", color=YEL, label_at=(40, 2)),
        Phasor(1j * XS * CURRENT, "j\N{MIDDLE DOT}Xs\N{MIDDLE DOT}I", tail=V + 0j, color=MUTE,
               label_at=(48, 0)),
        Phasor(E, "E", color=BLUE, label_at=(-14, -12)),
    ])
    angle_arc(c, frame, 70, 0, cmath.phase(E), "\N{GREEK SMALL LETTER DELTA} = 39,6\N{DEGREE SIGN}")
    phi = "\N{GREEK SMALL LETTER PHI} = 31,8\N{DEGREE SIGN}"
    angle_arc(c, frame, 40, cmath.phase(CURRENT), 0, phi)
    return c.render()
