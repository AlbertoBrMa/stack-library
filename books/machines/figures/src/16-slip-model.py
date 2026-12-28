"""Capítulo 16: modelo simplificado del par del motor de lata y una carga supuesta."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BG, BLUE, INK, MUTE, YEL
from figures.svg import Canvas

MU0, N, GAP = 4e-7 * math.pi, 600, 4.0e-3
R_TOTAL, V_HAT = 5.69 + 0.24, 12 * 63 / 255
A_EFF = math.pi * ((13e-3 + GAP) / 2) ** 2
L_COIL = N**2 * MU0 * A_EFF / GAP
SIGMA, WALL, RADIUS, WIDTH = 0.42 * 5.8e7, 0.1e-3, 33e-3, 13e-3 + GAP
T0, DRAG = 2e-6, 4e-9                     # carga supuesta: rozamiento y aire


def k_t(f: float) -> float:
    """Par por rad/s de deslizamiento, en N·m·s (modelo del capítulo)."""
    i_hat = V_HAT / abs(complex(R_TOTAL, 2 * math.pi * f * L_COIL))
    b_gap = 0.7 * MU0 * N * i_hat / GAP
    b1 = 1.5 * (2 / math.pi) * b_gap * math.sin(WIDTH / RADIUS / 2)
    return 0.5 * math.pi * SIGMA * WALL * WIDTH * RADIUS**3 * b1**2


def load(n: float) -> float:
    w = n * math.pi / 30
    return T0 + DRAG * w * w


def operating(f: float) -> float:
    lo, hi = 0.0, 60 * f
    for _ in range(50):
        n = (lo + hi) / 2
        if k_t(f) * (2 * math.pi * f - n * math.pi / 30) > load(n):
            lo = n
        else:
            hi = n
    return n


def draw() -> str:
    c = Canvas(660, 380)
    ax = Plot(80, 40, 500, 260, (0, 900), (0, 60))
    ax.frame(c, ticks(range(0, 901, 150)), ticks(range(0, 61, 10)), "velocidad (rpm)",
             "par (\N{MICRO SIGN}N·m)")
    for f in (5, 10, 15):
        ws = 2 * math.pi * f
        ax.curve(c, [(0, 1e6 * k_t(f) * ws), (60 * f, 0)], color=BLUE)
        n = operating(f)
        x, y = ax.px(n, 1e6 * load(n))
        c.circle(x, y, 4, fill=BG, stroke=INK)
        ax.note(c, n + 12, 1e6 * load(n) + 2.5, f"{n:.0f} rpm", color=INK)
        ax.label(c, 60 * f - 60, 1.5, f"{f} Hz", BLUE)
    ax.function(c, lambda n: 1e6 * load(n), color=YEL)
    ax.label(c, 700, 22, "carga supuesta", YEL)
    ax.label(c, 480, 56, "rectas: par del modelo con m = 0,5", MUTE)
    return c.render()
