"""Capítulo 2: la caída en R + jX con la misma corriente, en transporte y en media tensión."""

from figures.phasor import Phasor, PhasorFrame, draw_phasors, reference_axis
from figures.style import INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

CURRENT = 0.8 + 0j             # en fase con V2: solo potencia activa
SCALE = 330.0
CASES = (("Transporte: R/X = 0,15", complex(0.045, 0.30)),
         ("Media tensión: R/X ≈ 0,9", complex(0.28, 0.30)))
ROW = 190.0


def draw() -> str:
    c = Canvas(600, 2 * ROW)
    for k, (title, z) in enumerate(CASES):
        top = ROW * k
        c.text(20, top + 20, title, TextStyle(anchor="start", weight="600"))
        frame = PhasorFrame((40.0, top + 160), SCALE)
        reference_axis(c, frame.origin, 520)
        v2 = 1.0 + 0j
        ri = z.real * CURRENT
        jxi = 1j * z.imag * CURRENT
        draw_phasors(c, frame, [
            Phasor(v2, "V2", color=INK, label_at=(0, 14)),
            Phasor(ri, "R·I", tail=v2, color=YEL, label_at=(14, 12)),
            Phasor(jxi, "jX·I", tail=v2 + ri, color=YEL, label_at=(30, 0)),
            Phasor(v2 + ri + jxi, "V1", color=INK, label_angle=120),
        ])
        dv = abs(v2 + ri + jxi) - 1
        note = f"|V1| \N{MINUS SIGN} |V2| = {dv:.3f}".replace(".", ",") + " p.u. (I en fase con V2)"
        c.text(330, top + 50, note, TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
