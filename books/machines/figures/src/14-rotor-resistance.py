"""Capítulo 14: la curva de par con tres resistencias de rotor."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

V1 = 400 / math.sqrt(3)
R1, X1, X2, XM = 1.4, 2.2, 2.2, 75.0
W_S = 50 * math.pi
Z_TH = complex(R1, X1) * complex(0, XM) / complex(R1, X1 + XM)
V_TH = abs(V1 * complex(0, XM) / complex(R1, X1 + XM))


def torque(n: float, r2: float) -> float:
    s = 1 - n / 1500
    return 3 * V_TH**2 * (r2 / s) / (W_S * ((Z_TH.real + r2 / s) ** 2 + (Z_TH.imag + X2) ** 2))


def draw() -> str:
    c = Canvas(640, 370)
    ax = Plot(80, 40, 520, 250, (0, 1500), (0, 90))
    ax.frame(c, ticks(range(0, 1501, 300)), ticks(range(0, 91, 15)), "velocidad (rpm)",
             "par (N·m)")
    rpms = [k * 1499.0 / 300 for k in range(301)]
    for r2, color in ((1.1, BLUE), (2.2, MUTE), (4.557, YEL)):
        ax.curve(c, [(n, torque(n, r2)) for n in rpms], color=color)
    ax.label(c, 800, 7, "R2' = 1,1 Ω (jaula)", BLUE)
    ax.label(c, 700, 87, "2,2 Ω", MUTE)
    ax.label(c, 20, 86, "4,56 Ω: máximo al arrancar", YEL)
    return c.render()
