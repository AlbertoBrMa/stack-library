"""Capítulo 8: las dos soluciones de la red de dos nudos frente a la carga (la nariz)."""

import math

from figures.grid_model import LINE_Z_KM, Z_BASE_HV, ref_line
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

Z_LINE = LINE_Z_KM * ref_line("L12").km / Z_BASE_HV
R, X = Z_LINE.real, Z_LINE.imag
TAN_PHI = 0.4
POWER_FACTOR = math.cos(math.atan(TAN_PHI))


def solutions(p: float) -> tuple[float, float] | None:
    q = p * TAN_PHI
    b = 2 * (R * p + X * q) - 1
    c = (R**2 + X**2) * (p**2 + q**2)
    disc = b**2 - 4 * c
    if disc < 0:
        return None
    return math.sqrt((-b + math.sqrt(disc)) / 2), math.sqrt((-b - math.sqrt(disc)) / 2)


def branches() -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    upper, lower = [], []
    p = 0.0
    while (pair := solutions(p)) is not None:
        upper.append((p * 100, pair[0]))
        lower.append((p * 100, pair[1]))
        p += 0.005
    return upper, lower


def draw() -> str:
    c = Canvas(600, 340)
    ax = Plot(80, 40, 440, 220, (0, 700), (0, 1.1))
    ax.frame(c, ticks(range(0, 701, 100), unit="MW"), ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], 1),
             f"potencia activa de la carga (factor de potencia {decimal(POWER_FACTOR, 2)})",
             "tensión del nudo 2 (p.u.)",
             x_grid=True)
    upper, lower = branches()
    ax.curve(c, upper, color=BLUE)
    ax.curve(c, lower, color=YEL)
    ax.curve(c, [upper[-1], lower[-1]], color=MUTE)
    pair = solutions(2.0)
    if pair is not None:
        for v, color in ((pair[0], BLUE), (pair[1], YEL)):
            x, y = ax.px(200, v)
            c.circle(x, y, 4, fill=color)
    tip_p, tip_v = upper[-1]
    x, y = ax.px(tip_p, tip_v)
    c.circle(x, y, 4, fill=INK)
    ax.label(c, 210, 1.03, "solución alta: 0,937", BLUE)
    ax.label(c, 210, 0.06, "solución baja: 0,115", YEL)
    ax.label(c, 330, 0.66, "límite: unos 615 MW", INK)
    ax.label(c, 622, 0.85, "sin solución", MUTE)
    return c.render()
