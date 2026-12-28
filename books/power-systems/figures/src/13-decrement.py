"""Capítulo 13: envolvente de la corriente de una falta en bornes de G1 (valores de ejemplo)."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

XDS, XDT, XD = 0.20, 0.30, 2.0
TDS, TDT = 0.030, 1.0
T_END = 3.0


def envelope(t: float) -> float:
    return (1 / XD + (1 / XDT - 1 / XD) * math.exp(-t / TDT)
            + (1 / XDS - 1 / XDT) * math.exp(-t / TDS))


def draw() -> str:
    c = Canvas(640, 320)
    p = Plot(70, 30, 540, 220, (0, T_END), (0, 5.5))
    p.frame(c, ticks([0, 0.5, 1, 1.5, 2, 2.5, 3]), ticks([0, 1, 2, 3, 4, 5]),
            "tiempo (s)", "corriente eficaz (p.u. de G1)")
    for level, text in ((1 / XDS, "1/X''d = 5: subtransitoria"),
                        (1 / XDT, "1/X'd = 3,3: transitoria"),
                        (1 / XD, "1/Xd = 0,5: permanente")):
        p.curve(c, [(0, level), (T_END, level)], color=MUTE, dashed=True)
        p.label(c, 1.75, level + (0.25 if level > 1 else -0.25), text, MUTE)
    xs = [T_END * (k / 600) ** 2 for k in range(601)]
    p.function(c, envelope, xs, color=BLUE)
    return c.render()
