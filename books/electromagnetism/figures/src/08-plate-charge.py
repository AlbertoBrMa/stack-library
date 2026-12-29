"""Capítulo 8: densidad de carga a lo largo de una placa de un condensador de placas cuadradas.

Método de los momentos del capítulo: n por n cuadraditos por placa, potencial ±V/2 en el centro
de cada uno y, por simetría, la densidad opuesta en la placa de abajo.
"""

import math
from typing import Final

from figures.em_electro import SIGMA
from figures.em_model_constants import EPS0, K_COULOMB
from figures.linalg import solve
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

SIDE: Final = 0.10                     # m, placas cuadradas de 10 cm de lado
GAP: Final = 0.01                      # m de separación
CELLS: Final = 20                      # cuadraditos por lado, como en el capítulo
VOLTS: Final = 1.0
DOT_R: Final = 3.0


def top_plate_density() -> list[float]:
    """Densidad de cada cuadradito de la placa de arriba (C/m²), índice i·CELLS + j."""
    h = SIDE / CELLS
    cells = [((i + 0.5) * h - SIDE / 2, (j + 0.5) * h - SIDE / 2)
             for i in range(CELLS) for j in range(CELLS)]
    own = K_COULOMB * 4 * h * math.log(1 + math.sqrt(2))

    def influence(p: tuple[float, float], q: tuple[float, float]) -> float:
        same = own if p is q else K_COULOMB * h * h / math.dist(p, q)
        facing = K_COULOMB * h * h / math.sqrt(math.dist(p, q) ** 2 + GAP * GAP)
        return same - facing

    matrix = [[influence(p, q) for q in cells] for p in cells]
    return solve(matrix, [VOLTS / 2] * len(cells))


def draw() -> str:
    c = Canvas(600, 340)
    ax = Plot(70, 40, 480, 230, (-5.0, 5.0), (0.0, 2.0))
    ax.frame(c, ticks([-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5]), ticks([0, 0.5, 1, 1.5, 2]),
             "posición a lo largo de la placa (cm)", f"densidad de carga, {SIGMA}/(ε0·V/d)")
    ideal = EPS0 * VOLTS / GAP
    sigma = top_plate_density()
    h_cm = SIDE / CELLS * 100
    row = [((i + 0.5) * h_cm - SIDE * 50, sigma[i * CELLS + CELLS // 2] / ideal)
           for i in range(CELLS)]
    ax.function(c, lambda x: 1.0, color=MUTE, dashed=True)
    ax.curve(c, row, color=BLUE)
    for x, s in row:
        c.circle(*ax.px(x, s), DOT_R, fill=BLUE)
    ax.label(c, -1.5, 0.85, "condensador ideal", color=MUTE)
    return c.render()
