"""Capítulo 26: impedancia de onda |Eθ/Hφ| del dipolo elemental y de la espira pequeña."""

import math

from figures.em_model_constants import ETA0
from figures.plot_axes import Plot, decades, logspace, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

R_RANGE = (1e-3, 10.0)          # distancia en longitudes de onda
Z_RANGE = (1.0, 1e5)
X_TICKS = ticks([0.001, 0.01, 0.1, 1, 10])


def zw_dipole(r_lambda: float) -> complex:
    u = 1 / (2j * math.pi * r_lambda)
    return ETA0 * (1 + u + u * u) / (1 + u)


def zw_loop(r_lambda: float) -> complex:
    return ETA0**2 / zw_dipole(r_lambda)


def draw() -> str:
    c = Canvas(640, 380)
    p = Plot(80, 40, 520, 270, R_RANGE, Z_RANGE, x_log=True, y_log=True)
    p.frame(c, X_TICKS, decades(*Z_RANGE, "Ω"), "distancia r / λ", "|Zw|", x_grid=True)
    xs = logspace(*R_RANGE, 300)
    p.curve(c, [(x, abs(zw_dipole(x))) for x in xs], color=BLUE)
    p.curve(c, [(x, abs(zw_loop(x))) for x in xs], color=YEL)
    lo, hi = Z_RANGE
    edge = 1 / (2 * math.pi)
    c.line([p.px(edge, lo), p.px(edge, hi)], color=INK, dashed=True)
    c.line([p.px(R_RANGE[0], ETA0), p.px(R_RANGE[1], ETA0)], color=MUTE, dashed=True)
    p.label(c, 0.006, 2.5e4, "junto a un hilo (dipolo eléctrico)", BLUE)
    p.label(c, 0.0013, 1.6, "junto a una espira (dipolo magnético)", YEL)
    p.note(c, 9, 520, "η0 = 377 Ω", color=MUTE, anchor="end")
    p.note(c, edge * 1.1, 3.0, "r = λ/2π")
    return c.render()
