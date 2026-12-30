"""Capítulo 1: las cinco partes del libro y de qué depende cada una."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 600.0
BOX_W: Final = 270.0
BOX_H: Final = 62.0
ROW_GAP: Final = 40.0
SIDE_GAP: Final = 30.0
MARGIN: Final = 10.0
ROWS: Final = 4


def row_y(row: int) -> float:
    return MARGIN + row * (BOX_H + ROW_GAP)


def draw() -> str:
    d = BlockDiagram(WIDTH, row_y(ROWS) - ROW_GAP + MARGIN)
    centre_x = (WIDTH - BOX_W) / 2
    left_x = (WIDTH - SIDE_GAP) / 2 - BOX_W
    right_x = (WIDTH + SIDE_GAP) / 2
    first = d.box(centre_x, row_y(0), BOX_W, BOX_H, "I. Probabilidad",
                  ["1\N{EN DASH}6: sucesos, Bayes, variables, generadores"], tone=PLAIN)
    second = d.box(centre_x, row_y(1), BOX_W, BOX_H, "II. Varias variables y límites",
                   ["7\N{EN DASH}11: esperanza, sumas, TCL, Monte Carlo"], tone=PLAIN)
    stats = d.box(left_x, row_y(2), BOX_W, BOX_H, "III. Estadística",
                  ["12\N{EN DASH}16: estimar, intervalos, contrastes"], tone=ACCENT)
    procs = d.box(right_x, row_y(2), BOX_W, BOX_H, "IV. Procesos aleatorios y ruido",
                  ["17\N{EN DASH}22: espectro, ruido, colas, paseos"], tone=ACCENT)
    estim = d.box(centre_x, row_y(3), BOX_W, BOX_H, "V. Estimación",
                  ["23\N{EN DASH}24: Wiener y Kalman"], tone=WARM)
    d.arrow(first.bottom(), second.top())
    for target in (stats, procs):
        d.arrow(second.bottom(), target.top())
        d.arrow(target.bottom(), estim.top())
    return d.svg()
