"""Capítulo 10: Nyquist de la planta del motor normalizada, sin retardo y con 2 ms de retardo."""

import cmath

from figures.plot_axes import Plot, logspace, ticks
from figures.sig_laplace import nyquist_points, pole, s_axes
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

P1, P2 = 72.2596, 1779.0428
OMEGAS = [0.0, *logspace(1, 1e5, 1500)]


def plant(s: complex) -> complex:
    return 1 / ((1 + s / P1) * (1 + s / P2))


def delayed(s: complex) -> complex:
    return plant(s) * cmath.exp(-s * 2e-3)


def draw() -> str:
    c = Canvas(560, 360)
    ax = Plot(70, 30, 440, 240, (-1.1, 1.1), (-0.8, 0.4))
    ax.frame(c, ticks([-1, -0.5, 0, 0.5, 1], 1), ticks([-0.8, -0.4, 0, 0.4], 1),
             "parte real", "parte imaginaria", x_grid=True)
    s_axes(c, ax)
    ax.curve(c, nyquist_points(delayed, OMEGAS), color=YEL)
    ax.curve(c, nyquist_points(plant, OMEGAS), color=BLUE)
    pole(c, ax, complex(-1, 0), color=INK)
    ax.note(c, -1, 0.08, "\N{MINUS SIGN}1", color=INK, anchor="middle")
    ax.label(c, 0.35, -0.62, "sin retardo", BLUE)
    ax.label(c, -0.6, -0.42, "con 2 ms de retardo", YEL)
    ax.note(c, 1.0, 0.07, "\N{GREEK SMALL LETTER OMEGA} = 0", color=INK, anchor="middle")
    return c.render()
