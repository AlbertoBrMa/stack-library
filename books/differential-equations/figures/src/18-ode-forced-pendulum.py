"""Capítulo 18: sección de Poincaré del péndulo forzado y amortiguado con A = 1,5.

Un punto (θ, ω) por cada periodo de la fuerza durante 3000 periodos, tras 100 de transitorio
(Q = 2, ωd = 2/3, 100 pasos de RK4 por periodo y el seno polinómico de `ode_num_chaos`).
"""

import math
from typing import Final

from figures.ode_num_chaos import poincare
from figures.plot_axes import Plot, ticks
from figures.style import BLUE
from figures.svg import Canvas, num

DRIVE: Final = 1.5
PERIODS: Final = 3000
DOT: Final = 2.0                             # lado de cada cuadradito, en píxeles
PLOT: Final = Plot(70.0, 30.0, 460.0, 300.0, (-math.pi, math.pi), (-1.0, 3.0))


def draw() -> str:
    c = Canvas(580, 400)
    minus = "\N{MINUS SIGN}"
    angles = [(-math.pi, f"{minus}π"), (-math.pi / 2, f"{minus}π/2"), (0.0, "0"),
              (math.pi / 2, "π/2"), (math.pi, "π")]
    PLOT.frame(c, angles, ticks([-1.0, 0.0, 1.0, 2.0, 3.0]), "ángulo θ (rad)",
               "velocidad angular ω", x_grid=True)
    squares = []
    for th, w in poincare(DRIVE, PERIODS):
        x, y = PLOT.px(th, w)
        squares.append(f"M{num(x - DOT / 2)} {num(y)}h{num(DOT)}")
    c.path("".join(squares), stroke=BLUE, width=DOT)
    return c.render()
