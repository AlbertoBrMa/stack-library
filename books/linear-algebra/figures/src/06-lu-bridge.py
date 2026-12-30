"""Capítulo 6: G = L·U para el puente, con los multiplicadores en L y los pivotes en U."""

from figures.la_matrix import CELL_H, Cell, matrix, operator
from figures.la_sys import short_rows
from figures.la_sys_model import bridge_matrix, lu
from figures.style import ACCENT, WARM, Tone
from figures.svg import Canvas, TextStyle

LEFT = 10
TOP = 34
LABEL = TextStyle(weight="600")


def draw() -> str:
    g = bridge_matrix()
    lower, upper = lu(g)
    n = len(g)
    below: dict[Cell, Tone] = {(i, j): WARM for i in range(n) for j in range(i)}
    diagonal: dict[Cell, Tone] = {(k, k): ACCENT for k in range(n)}
    c = Canvas(690, TOP + n * CELL_H + 12)
    x: float = LEFT
    for name, rows, marks, sign in (("G", g, {}, "="), ("L", lower, below, "·"),
                                    ("U", upper, diagonal, None)):
        box = matrix(c, x, TOP, short_rows(rows), marks=marks)
        c.text(box.x + box.width / 2, TOP - 16, name, LABEL)
        if sign is not None:
            x = operator(c, box, sign)
    return c.render()
