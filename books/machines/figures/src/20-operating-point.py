"""Capítulo 20: el punto de trabajo del motor primario y el generador cargado."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

K_DC, R_DC, I0 = 0.013901, 12 / 5.08, 0.15
T_F = K_DC * I0
KE = 60 / (2 * math.pi * 920)
T_G0 = 0.5 * KE
P, R_PH, L_PH, VT = 6, 0.071, 20e-6, 0.02585
RPM = 2 * math.pi / 60


def v_diode(i: float) -> float:
    return 1.1 * VT * math.log(max(i, 1e-9) / 5e-6) + 0.025 * i


def v_dc(w: float, r_load: float) -> float:
    v = 3 / math.pi * KE * w
    for _ in range(50):
        i = v / r_load
        v = 3 / math.pi * KE * w - 3 / math.pi * P * w * L_PH * i - 2 * R_PH * i - 2 * v_diode(i)
    return max(v, 0.0)


def generator(n: float, r_load: float) -> float:
    w = n * RPM
    v = v_dc(w, r_load)
    i = v / r_load
    return ((v + 2 * v_diode(i) + 2 * R_PH * i) * i / w + T_G0) * 1000


def motor(n: float) -> float:
    return (K_DC * (12 - K_DC * n * RPM) / R_DC - T_F) * 1000


def draw() -> str:
    c = Canvas(620, 360)
    ax = Plot(70, 40, 500, 240, (0, 8000), (0, 70))
    ax.frame(c, ticks(range(0, 8001, 2000)), ticks(range(0, 71, 10)), "velocidad (rpm)",
             "par (mN\N{MIDDLE DOT}m)", x_grid=True)
    ns = [50 * k for k in range(20, 161)]
    ax.curve(c, [(n, motor(n)) for n in [0.0, 8000.0]], color=INK)
    ax.curve(c, [(n, generator(n, 10)) for n in ns], color=BLUE)
    ax.curve(c, [(n, generator(n, 4.7)) for n in ns], color=YEL)
    x, y = ax.px(6692, motor(6692))
    c.circle(x, y, 4.5, fill=INK)
    ax.label(c, 700, 60, "motor primario a 12 V", INK)
    ax.label(c, 1000, 16, "generador con 10 \N{OHM SIGN}", BLUE)
    ax.label(c, 1000, 25, "generador con 4,7 \N{OHM SIGN}", YEL)
    ax.label(c, 4600, 3, "6690 rpm, 11 mN\N{MIDDLE DOT}m", MUTE)
    return c.render()
