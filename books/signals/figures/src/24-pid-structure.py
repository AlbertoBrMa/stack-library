"""Capítulo 24: el PID digital del capítulo, con peso b, anti-windup y derivada filtrada."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, WARM

DOT = "\N{MIDDLE DOT}"
MINUS = "\N{MINUS SIGN}"


def draw() -> str:
    d = BlockDiagram(680, 276)
    p = d.box(110, 20, 130, 56, "P", [f"Kp{DOT}(b{DOT}r {MINUS} y)"])
    i = d.box(110, 100, 130, 56, "I", [f"+= Kp{DOT}Ts/Ti{DOT}e"], tone=ACCENT)
    dd = d.box(110, 200, 130, 56, "D", [f"{MINUS}Kp{DOT}Td{DOT}s sobre y", "filtro Td/N"])
    d.label(16, 38, "r", anchor="start", mono=True)
    d.arrow((30, 38), p.left(0.32))
    d.label(16, 232, "y", anchor="start", mono=True)
    d.arrow((30, 228), dd.left())
    d.arrow((50, 228), (50, 58), p.left(0.68))
    d.label(64, 118, "e", anchor="start", mono=True)
    d.arrow((64, 128), i.left())
    s = d.box(300, 106, 44, 44, "\N{GREEK CAPITAL LETTER SIGMA}")
    d.arrow(p.right(), (322, 48), s.top())
    d.arrow(i.right(), s.left())
    d.arrow(dd.right(), (322, 228), s.bottom())
    sat = d.box(400, 98, 130, 60, "Saturación", ["0 a 10,08 W"], tone=WARM)
    d.arrow(s.right(), sat.left())
    d.label(372, 118, "v", mono=True)
    d.arrow(sat.right(), (664, 128))
    d.label(605, 116, "u: calefactor", size=12)
    d.arrow((580, 128), (580, 180), (210, 180), i.bottom(0.77), dashed=True)
    d.label(460, 198, f"retrocálculo: (u {MINUS} v){DOT}Ts/Tt", color=MUTE)
    return d.svg()
