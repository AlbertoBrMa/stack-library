"""Capítulo 6: límites de transporte de una línea de 220 kV frente a su longitud."""

import math

from figures.grid_model import LOSSLESS_ZC, U_HV_KV, abcd
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

U = U_HV_KV * 1e3
AMPACITY_A = 1000.0
DELTA_MAX = math.radians(30)           # ángulo de transporte del límite de estabilidad
THERMAL = math.sqrt(3) * U * AMPACITY_A / 1e6
SIL = round(U**2 / LOSSLESS_ZC / 1e6, 1)


def stability(km: float) -> float:
    return U**2 / abs(abcd(km)[1]) * math.sin(DELTA_MAX) / 1e6


def drop(km: float) -> float:
    """Mayor potencia con factor de potencia 1 que deja el final al 95 %, en pasos de 1 MW."""
    a, b = abcd(km)
    vr = 0.95 * U / math.sqrt(3)
    p = 0.0
    while abs(a * vr + b * (p * 1e6 / 3 / vr)) * math.sqrt(3) <= U:
        p += 1
    return p


def draw() -> str:
    c = Canvas(620, 370)
    ax = Plot(80, 40, 440, 260, (0, 600), (50, 4000), y_log=True)
    ax.frame(c, ticks(range(0, 601, 100), unit="km"), ticks([50, 100, 200, 500, 1000, 2000]),
             "longitud de la línea", "potencia máxima (MW o MVA)", x_grid=True)
    lengths = [float(km) for km in range(20, 601, 10)]
    ax.curve(c, [(20, THERMAL), (600, THERMAL)], color=INK)
    ax.curve(c, [(km, drop(km)) for km in lengths], color=BLUE)
    ax.curve(c, [(km, stability(km)) for km in lengths], color=YEL)
    ax.curve(c, [(0, SIL), (600, SIL)], color=MUTE)
    ax.label(c, 400, 480, f"térmico: {THERMAL:.0f} MVA", INK)
    ax.label(c, 30, 70, "caída de tensión del 5 %", BLUE)
    ax.label(c, 70, 1500, "estabilidad (δ = 30°)", YEL)
    ax.label(c, 20, 112, f"SIL: {decimal(SIL)} MW", MUTE)
    return c.render()
