"""Capítulo 1: las cinco partes del libro y de qué depende cada una."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 560.0
BOX_W: Final = 220.0
BOX_H: Final = 62.0
ROW_GAP: Final = 44.0
SIDE_GAP: Final = 80.0
MARGIN: Final = 10.0
ROWS: Final = 4


def row_y(row: int) -> float:
    return MARGIN + row * (BOX_H + ROW_GAP)


def draw() -> str:
    d = BlockDiagram(WIDTH, row_y(ROWS) - ROW_GAP + MARGIN)
    centre_x = (WIDTH - BOX_W) / 2
    left_x = (WIDTH - SIDE_GAP) / 2 - BOX_W
    right_x = (WIDTH + SIDE_GAP) / 2
    vectors = d.box(centre_x, row_y(0), BOX_W, BOX_H, "I. Vectores y matrices",
                    ["capítulos 1\N{EN DASH}4"], tone=PLAIN)
    systems = d.box(centre_x, row_y(1), BOX_W, BOX_H, "II. Sistemas de ecuaciones",
                    ["capítulos 5\N{EN DASH}9"], tone=PLAIN)
    spaces = d.box(left_x, row_y(2), BOX_W, BOX_H, "III. Espacios vectoriales",
                   ["10\N{EN DASH}14: rango, proyecciones, QR"], tone=ACCENT)
    eigen = d.box(right_x, row_y(2), BOX_W, BOX_H, "IV. Autovalores",
                  ["15\N{EN DASH}19: potencias, Markov"], tone=ACCENT)
    practice = d.box(centre_x, row_y(3), BOX_W, BOX_H, "V. La SVD y la práctica",
                     ["capítulos 20\N{EN DASH}24"], tone=WARM)
    d.arrow(vectors.bottom(), systems.top())
    for target in (spaces, eigen):
        d.arrow(systems.bottom(), target.top())
        d.arrow(target.bottom(), practice.top())
    d.arrow(spaces.right(), eigen.left())
    return d.svg()
