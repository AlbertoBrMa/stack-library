"""Capítulo 14: los ceros que pone cada reflexión de Householder en una matriz de 4 por 3."""

from typing import Final

from figures.la_matrix import Box, Cell, matrix
from figures.style import ACCENT, INK, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

ROWS: Final = 4
COLS: Final = 3
TOP: Final = 40
START_X: Final = 20.0
ARROW_W: Final = 62
FULL: Final = "\N{MULTIPLICATION SIGN}"
ZERO: Final = "0"
LABELS: Final = ("A", "H₁·A", "H₂·H₁·A", "R")
REFLECTORS: Final = ("H₁", "H₂", "H₃")


def _entries(step: int) -> list[list[str]]:
    """Tras `step` reflexiones, las columnas 0…step-1 son cero por debajo de la diagonal."""
    return [[ZERO if j < step and i > j else FULL for j in range(COLS)] for i in range(ROWS)]


def _new_zeros(step: int) -> dict[Cell, Tone]:
    j = step - 1
    return {(i, j): ACCENT for i in range(j + 1, ROWS)} if step > 0 else {}


def _arrow(c: Canvas, box: Box, label: str) -> float:
    x0, x1 = box.right + 10, box.right + ARROW_W - 10
    c.arrow([(x0, box.middle), (x1, box.middle)], color=INK)
    c.text((x0 + x1) / 2, box.middle - 14, label, TextStyle(size=SMALL_SIZE))
    return box.right + ARROW_W


def draw() -> str:
    c = Canvas(560, 170)
    x = START_X
    for step, name in enumerate(LABELS):
        box = matrix(c, x, TOP, _entries(step), marks=_new_zeros(step))
        c.text(box.x + box.width / 2, TOP - 18, name)
        if step < len(REFLECTORS):
            x = _arrow(c, box, REFLECTORS[step])
    return c.render()
