"""Capítulo 7: curva de capacidad del generador G1 (500 MVA, Xd = 2,0, E máxima 2,666)."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

SN, XD, E_MAX = 500.0, 2.0, 2.666
P_TURBINE = 425.0
Q_STABILITY = -SN / XD
Q_AXIS_MIN = -300.0
POINT = (122.88, 307.78)      # (Q, P) del G1 en la red de referencia


def q_field(p: float) -> float:
    pu = p / SN
    return (math.sqrt((E_MAX / XD) ** 2 - pu**2) - 1 / XD) * SN


def q_low(p: float) -> float:
    return max(-math.sqrt(max(SN**2 - p**2, 0)), Q_STABILITY)


def draw() -> str:
    c = Canvas(600, 400)
    ax = Plot(80, 40, 460, 290, (-300, 500), (0, 550))
    ax.frame(c, ticks(range(-300, 501, 100)), ticks(range(0, 501, 100)),
             "potencia reactiva (Mvar): ← absorbe · entrega →", "potencia activa (MW)",
             x_grid=True)
    steps = [P_TURBINE * k / 60 for k in range(61)]
    region = [ax.px(q_field(p), p) for p in steps]
    region += [ax.px(q_low(p), p) for p in reversed(steps)]
    c.polygon(region, fill=BLUE_BG)
    ax.curve(c, [(q_field(p), p) for p in steps], color=BLUE)
    ax.curve(c, [(q_low(P_TURBINE), P_TURBINE), (q_field(P_TURBINE), P_TURBINE)], color=YEL)
    ax.curve(c, [(Q_STABILITY, 0), (Q_STABILITY, P_TURBINE)], color=INK)
    circle = [(SN * math.cos(math.radians(a)), SN * math.sin(math.radians(a)))
              for a in range(0, 181, 2)]
    ax.curve(c, [(q, p) for q, p in circle if q >= Q_AXIS_MIN], color=MUTE, dashed=True)
    x, y = ax.px(*POINT)
    c.circle(x, y, 4.5, fill=INK)
    ax.note(c, POINT[0] + 12, POINT[1] - 30, "G1: 307,8 MW, 122,9 Mvar")
    ax.label(c, 150, 470, "turbina: 425 MW", YEL)
    ax.label(c, 280, 120, "campo", BLUE)
    ax.label(c, -245, 200, "estabilidad", INK)
    ax.label(c, 330, 410, "estátor (500 MVA)", MUTE)
    return c.render()
