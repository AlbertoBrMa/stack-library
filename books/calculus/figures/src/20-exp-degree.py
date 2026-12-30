"""Capítulo 20: cota del error de Taylor para e^r con |r| ≤ ln2/2, frente al grado."""

import math
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import power_ticks
from figures.calc_series import lagrange_bound
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

MAX_DEGREE: Final = 16
CHOSEN: Final = 13
R_MAX: Final = math.log(2) / 2
DERIVATIVE_BOUND: Final = math.sqrt(2)  # e^t ≤ e^(ln2/2) = √2 en el intervalo
HALF_ULP: Final = 2.0**-53
Y_RANGE: Final = (1e-24, 1.0)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 270, (0.0, MAX_DEGREE), Y_RANGE, y_log=True)
    ax.frame(c, ticks(range(0, MAX_DEGREE + 1, 2)), power_ticks(range(-24, 1, 4)),
             "grado n del polinomio", "cota del error de e^r")
    ax.curve(c, [(0.0, HALF_ULP), (float(MAX_DEGREE), HALF_ULP)], color=YEL)
    bounds = [(n, lagrange_bound(DERIVATIVE_BOUND, R_MAX, n)) for n in range(1, MAX_DEGREE + 1)]
    dots(ax, c, bounds, color=BLUE)
    chosen = lagrange_bound(DERIVATIVE_BOUND, R_MAX, CHOSEN)
    dots(ax, c, [(CHOSEN, chosen)], color=YEL, hollow=True)
    ax.label(c, 1.0, 1e-15, "2⁻⁵³ ≈ 1,1·10⁻¹⁶: media ulp de 1", YEL)
    ax.label(c, 8.6, 1e-5, "√2·0,347ⁿ⁺¹/(n + 1)!", BLUE)
    ax.label(c, 7.2, 1e-19, "grado 13: cota 6·10⁻¹⁸", YEL)
    return c.render()
