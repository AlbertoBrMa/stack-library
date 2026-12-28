"""Capítulo 17: curvas V del alternador de ejemplo (corriente frente a excitación)."""

import cmath
import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

V, XS = 1.0, 2.0
POWERS = [(0.0, INK, "P = 0"), (0.5, YEL, "P = 0,5"), (0.85, BLUE, "P = 0,85")]


def current(e: float, p: float) -> float | None:
    s = p * XS / (e * V)
    if s > 1:
        return None
    d = math.asin(s)
    return abs((e * cmath.exp(1j * d) - V) / (1j * XS))


def draw() -> str:
    c = Canvas(620, 370)
    ax = Plot(70, 40, 500, 250, (0, 3.2), (0, 1.4))
    ax.frame(c, ticks([0, 0.8, 1.6, 2.4, 3.2], 1), ticks([0, 0.35, 0.7, 1.05, 1.4], 2),
             "fuerza electromotriz E (por unidad), proporcional a la corriente de campo",
             "corriente del estátor (por unidad)", x_grid=True)
    es = [0.02 * k for k in range(1, 161)]
    for p, color, _ in POWERS:
        pts = [(e, i) for e in es if (i := current(e, p)) is not None]
        ax.curve(c, pts, color=color)
    unity = [(math.hypot(V, p * XS), p) for p in [k / 20 for k in range(0, 21)]]
    ax.curve(c, unity, color=MUTE, dashed=True)
    ax.label(c, 0.15, 0.55, "P = 0", INK)
    ax.label(c, 0.95, 0.8, "P = 0,5", YEL)
    ax.label(c, 1.45, 1.2, "P = 0,85", BLUE)
    ax.note(c, 1.45, 1.0, "subexcitado", color=MUTE, anchor="end")
    ax.note(c, 2.0, 0.25, "sobreexcitado", color=MUTE)
    ax.label(c, 2.0, 1.1, "factor de potencia 1", MUTE)
    return c.render()
