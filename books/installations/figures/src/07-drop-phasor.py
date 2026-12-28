"""Capítulo 7: diagrama de fasores de la caída de tensión en una línea (ángulos exagerados)."""

import cmath
import math

from figures.phasor import Phasor, PhasorFrame, angle_arc, draw_phasors
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

PHI = math.radians(35)          # desfase de la corriente, exagerado
U2 = 4.0                        # unidades del diagrama
RI, XI = 1.8, 2.5               # caídas en R y en X, exageradas para que se vean
ARC_STEPS = 30
NOTE = TextStyle(size=SMALL_SIZE)
SIDE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    c = Canvas(640, 350)
    frame = PhasorFrame((50.0, 165.0), 65.0)
    current = cmath.exp(-1j * PHI)
    ri = RI * current
    jxi = 1j * XI * current
    u1 = U2 + ri + jxi
    draw_phasors(c, frame, [
        Phasor(complex(U2), "U2", label_at=(0, 14)),
        Phasor(2.2 * current, "I", color=MUTE, label_angle=-60),
        Phasor(ri, "R·I", tail=complex(U2), color=BLUE, label_at=(-24, 10)),
        Phasor(jxi, "jX·I", tail=complex(U2) + ri, color=YEL, label_at=(40, 34)),
        Phasor(u1, "U1", label_angle=120),
    ])
    angle_arc(c, frame, 80, -PHI, 0, "φ")
    # Arco de radio |U1| hasta el eje: donde cae es el módulo; la proyección queda un poco antes.
    top = cmath.phase(u1)
    radius = abs(u1)
    arc = [frame.px(cmath.rect(radius, top * (1 - k / ARC_STEPS))) for k in range(ARC_STEPS + 1)]
    c.line(arc, color=MUTE, width=THIN, dashed=True)
    projection = complex(u1.real, 0)
    c.line([frame.px(u1), frame.px(projection)], color=MUTE, width=THIN, dashed=True)
    c.line([frame.px(complex(U2)), frame.px(projection)], color=INK, width=3)
    x0, x1 = frame.px(complex(U2))[0], frame.px(projection)[0]
    y = frame.px(complex(U2) + ri)[1] + 40
    for x in (x0, x1):
        c.line([(x, y - 6), (x, y + 6)], color=INK, width=THIN)
    c.line([(x0, y), (x1, y)], color=INK, width=THIN)
    c.text((x0 + x1) / 2, y + 18, "ΔU ≈ R·I·cos φ + X·I·sen φ", NOTE)
    end = frame.px(complex(radius))
    c.text(end[0] + 8, end[1] + 46, "|U1| sobre el eje: la", SIDE)
    c.text(end[0] + 8, end[1] + 62, "diferencia con la", SIDE)
    c.text(end[0] + 8, end[1] + 78, "proyección es el error", SIDE)
    return c.render()
