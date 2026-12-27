"""Capítulo 9: bisect_left y bisect_right sobre una lista con valores repetidos."""

from figures.dsa import CELL_H
from figures.dsa_sort import INDICES_BELOW, POINTERS_ABOVE, Step, array_steps, span
from figures.style import ACCENT, BLUE
from figures.svg import Canvas

VALUES = ["3", "5", "5", "5", "8", "9"]
CELL_W = 44
LABEL_W = 70
TOP = 6
GAP = 40

STEPS = [
    Step("x = 5", VALUES, {1: ACCENT, 2: ACCENT, 3: ACCENT},
         {1: "left = 1", 4: "right = 4"}, indices=True),
    Step("x = 7", VALUES, {}, {4: "left = right = 4"}, indices=True),
]


def draw() -> str:
    c = Canvas(420, 250)
    array_steps(c, 0, TOP, STEPS, label_w=LABEL_W, cell_w=CELL_W, gap=GAP)
    x0 = LABEL_W + CELL_W
    y = TOP + POINTERS_ABOVE + CELL_H + INDICES_BELOW + 6
    span(c, x0 + 4, x0 + 3 * CELL_W - 4, y, "tres copias de 5", color=BLUE)
    return c.render()
