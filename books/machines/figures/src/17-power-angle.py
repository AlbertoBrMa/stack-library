"""Capítulo 17: potencia frente al ángulo de carga, rotor liso y polos salientes."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

E, V, XD, XQ = 2.666, 1.0, 2.0, 1.2
PM = 0.85


def smooth(d: float) -> float:
    return E * V * math.sin(math.radians(d)) / XD


def salient(d: float) -> float:
    r = math.radians(d)
    return smooth(d) + V**2 * (1 / XQ - 1 / XD) * math.sin(2 * r) / 2


def draw() -> str:
    c = Canvas(620, 360)
    ax = Plot(70, 40, 500, 240, (0, 180), (0, 1.6))
    x_ticks = ticks(range(0, 181, 30), unit="\N{DEGREE SIGN}")
    x_name = "ángulo de carga \N{GREEK SMALL LETTER DELTA}"
    ax.frame(c, x_ticks, ticks([0, 0.5, 1.0, 1.5], 1), x_name, "potencia activa (por unidad)",
             x_grid=True)
    ax.function(c, salient, color=YEL)
    ax.function(c, smooth, color=BLUE)
    ax.curve(c, [(0, PM), (180, PM)], color=MUTE, dashed=True)
    for d in (39.6, 140.4):
        x, y = ax.px(d, PM)
        c.circle(x, y, 4, fill=INK)
    ax.label(c, 2, 0.93, "turbina: 0,85", MUTE)
    ax.label(c, 18, 0.62, "estable", INK)
    ax.label(c, 141, 0.62, "inestable", INK)
    ax.label(c, 90, 1.43, "rotor liso", BLUE)
    ax.label(c, 4, 1.45, "polos salientes", YEL)
    return c.render()
