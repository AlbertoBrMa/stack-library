"""Capítulo 1: las cinco partes del libro y de qué depende cada una."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 560.0
BOX_W: Final = 230.0
BOX_H: Final = 62.0
ROW_GAP: Final = 44.0
SIDE_GAP: Final = 60.0
MARGIN: Final = 10.0
ROWS: Final = 4


def row_y(row: int) -> float:
    return MARGIN + row * (BOX_H + ROW_GAP)


def draw() -> str:
    d = BlockDiagram(WIDTH, row_y(ROWS) - ROW_GAP + MARGIN)
    centre_x = (WIDTH - BOX_W) / 2
    left_x = (WIDTH - SIDE_GAP) / 2 - BOX_W
    right_x = (WIDTH + SIDE_GAP) / 2
    first = d.box(centre_x, row_y(0), BOX_W, BOX_H, "I. Primer orden",
                  ["capítulos 1\N{EN DASH}5"], tone=PLAIN)
    second = d.box(left_x, row_y(1), BOX_W, BOX_H, "II. Segundo orden",
                   ["6\N{EN DASH}9: oscilaciones, Laplace"], tone=ACCENT)
    systems = d.box(right_x, row_y(1), BOX_W, BOX_H, "III. Sistemas",
                    ["10\N{EN DASH}14: plano de fases"], tone=ACCENT)
    numeric = d.box(centre_x, row_y(2), BOX_W, BOX_H, "IV. Métodos numéricos",
                    ["15\N{EN DASH}19: paso adaptativo, rigidez"], tone=WARM)
    pde = d.box(centre_x, row_y(3), BOX_W, BOX_H, "V. Derivadas parciales",
                ["20\N{EN DASH}24: calor, ondas, contorno"], tone=WARM)
    for target in (second, systems):
        d.arrow(first.bottom(), target.top())
        d.arrow(target.bottom(), numeric.top())
    d.arrow(second.right(), systems.left())
    d.arrow(numeric.bottom(), pde.top())
    return d.svg()
