"""Capítulo 12: campo en el entrehierro en vacío y con reacción de inducido saturada."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

POLE = 63.0          # semiancho de la pieza polar, en grados eléctricos (arco polar del 70 %)
REACTION = 0.5
B_SAT = 1.25


def saturate(b: float) -> float:
    return math.tanh(b / B_SAT) / math.tanh(1 / B_SAT)


def field(theta: float, load: bool) -> float:
    for center, sign in ((90.0, 1.0), (270.0, -1.0)):
        x = theta - center
        if abs(x) <= POLE:
            if not load:
                return sign
            return sign * saturate(1.0 - REACTION * x / POLE)
    return 0.0


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 520, 240, (0, 360), (-1.4, 1.4))
    ax.frame(c, [(v, f"{v}°") for v in range(0, 361, 90)], ticks([-1, -0.5, 0, 0.5, 1], 1),
             "posición en el entrehierro (grados eléctricos)", "densidad de flujo (relativa)")
    xs = [k * 0.25 for k in range(1441)]
    ax.curve(c, [(x, field(x, load=False)) for x in xs], color=MUTE, dashed=True)
    ax.curve(c, [(x, field(x, load=True)) for x in xs], color=BLUE)
    ax.label(c, 120, 1.25, "con carga", BLUE)
    ax.label(c, 140, 0.75, "vacío", MUTE)
    ax.note(c, 90, -0.2, "polo N", color=MUTE, anchor="middle")
    ax.note(c, 270, 0.2, "polo S", color=MUTE, anchor="middle")
    ax.note(c, 0, -1.25, " neutra", color=MUTE, anchor="start")
    ax.note(c, 180, -1.25, "neutra", color=MUTE, anchor="middle")
    return c.render()
