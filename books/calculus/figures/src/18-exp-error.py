"""Capítulo 18: error del polinomio de Taylor de e^x en x = 1 frente al grado, con su cota."""

import math
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import power_ticks
from figures.calc_series import exp_taylor, lagrange_bound
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

MAX_DEGREE: Final = 22
DERIVATIVE_BOUND: Final = 3.0           # e^t ≤ e < 3 entre 0 y 1
FLOOR: Final = 1e-17                    # el error exacto 0 no cabe en un eje logarítmico
Y_RANGE: Final = (1e-23, 10.0)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 270, (0.0, MAX_DEGREE), Y_RANGE, y_log=True)
    y_ticks = power_ticks(range(-20, 1, 4))
    ax.frame(c, ticks(range(0, MAX_DEGREE + 1, 2)), y_ticks, "grado n", "error al calcular e")
    degrees = range(MAX_DEGREE + 1)
    bound = [(n, lagrange_bound(DERIVATIVE_BOUND, 1.0, n)) for n in degrees]
    ax.curve(c, bound, color=MUTE, dashed=True)
    epsilon = 2.0**-52
    ax.curve(c, [(0.0, epsilon), (float(MAX_DEGREE), epsilon)], color=YEL)
    errors = [(n, max(abs(exp_taylor(1.0, n) - math.e), FLOOR)) for n in degrees]
    dots(ax, c, errors, color=BLUE)
    ax.label(c, 9.5, 1e-4, "error real", BLUE)
    ax.label(c, 13.0, 1e-19, "cota 3/(n + 1)!", MUTE)
    ax.label(c, 0.5, 1e-14, "2⁻⁵² ≈ 2,2·10⁻¹⁶: el redondeo", YEL)
    return c.render()
