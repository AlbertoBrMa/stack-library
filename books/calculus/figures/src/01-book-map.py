"""Capítulo 1: las cinco partes del libro y de qué depende cada una."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 560.0
BOX_W: Final = 220.0
BOX_H: Final = 62.0
ROW_GAP: Final = 48.0
SIDE_GAP: Final = 80.0
MARGIN: Final = 10.0


def row_y(row: int) -> float:
    return MARGIN + row * (BOX_H + ROW_GAP)


def draw() -> str:
    d = BlockDiagram(WIDTH, row_y(4) - ROW_GAP + MARGIN)
    centre_x = (WIDTH - BOX_W) / 2
    left_x = (WIDTH - SIDE_GAP) / 2 - BOX_W
    right_x = (WIDTH + SIDE_GAP) / 2
    basics = d.box(centre_x, row_y(0), BOX_W, BOX_H, "I. Funciones y límites",
                   ["capítulos 1\N{EN DASH}4"], tone=PLAIN)
    change = d.box(left_x, row_y(1), BOX_W, BOX_H, "II. Derivadas",
                   ["5\N{EN DASH}9: cuánto cambia"], tone=ACCENT)
    total = d.box(right_x, row_y(1), BOX_W, BOX_H, "III. Integrales",
                  ["10\N{EN DASH}16: cuánto se acumula"], tone=ACCENT)
    series = d.box(centre_x, row_y(2), BOX_W, BOX_H, "IV. Series y complejos",
                   ["capítulos 17\N{EN DASH}20"], tone=WARM)
    multi = d.box(centre_x, row_y(3), BOX_W, BOX_H, "V. Varias variables",
                  ["capítulos 21\N{EN DASH}26"], tone=WARM)
    for target in (change, total):
        d.arrow(basics.bottom(), target.top())
        d.arrow(target.bottom(), series.top())
    d.arrow(change.right(), total.left(), both=True)
    d.label(WIDTH / 2, change.right()[1] - 12, "cap. 11")
    d.arrow(series.bottom(), multi.top())
    return d.svg()

