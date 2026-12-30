"""Capítulo 4: cuatro formas de leer el mismo producto A·B = C."""

from collections.abc import Mapping, Sequence
from typing import Final

from figures.la_matrix import Cell, column_marks, entries, matrix, operator, row_marks
from figures.linalg import mat_mat
from figures.style import ACCENT, INK, SOLID, WARM, Tone
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
PANEL_H: Final = 118.0
TITLE_H: Final = 24.0
LEFT: Final = 10.0
A: Final = ((1, 2, 0), (-1, 3, 2))
B: Final = ((2, 1), (0, -1), (4, 3))
TITLE: Final = TextStyle(anchor="start", color=INK)

type Grid = Sequence[Sequence[float]]
type Marks = Mapping[Cell, Tone]


def outer(a: Grid, b: Grid, k: int) -> list[list[float]]:
    return [[a[i][k] * b[k][j] for j in range(len(b[0]))] for i in range(len(a))]


def chain(c: Canvas, top: float, title: str, items: Sequence[tuple[Grid, Marks, str]]) -> None:
    """Título y una fila de matrices separadas por operadores («·», «+», «=»)."""
    c.text(LEFT, top + TITLE_H / 2, title, TITLE)
    x = LEFT + 20
    for grid, marks, symbol in items:
        y = top + TITLE_H + (3 - len(grid)) * 13
        box = matrix(c, x, y, entries(grid), marks=marks)
        x = operator(c, box, symbol) if symbol else box.right


def all_cells(rows: int, columns: int, tone: Tone) -> dict[Cell, Tone]:
    return {(i, j): tone for i in range(rows) for j in range(columns)}


def draw() -> str:
    c = Canvas(WIDTH, 4 * PANEL_H)
    prod = mat_mat(A, B)
    c21 = "c\N{SUBSCRIPT TWO}\N{SUBSCRIPT ONE}"
    chain(c, 0, f"1. Filas por columnas: {c21} = fila 2 de A · columna 1 de B",
          [(A, row_marks(1, 3, ACCENT), "·"), (B, column_marks(0, 3, WARM), "="),
           (prod, {(1, 0): SOLID}, "")])
    chain(c, PANEL_H, "2. Por columnas: columna 1 de C = A · columna 1 de B",
          [(A, all_cells(2, 3, ACCENT), "·"), (B, column_marks(0, 3, WARM), "="),
           (prod, column_marks(0, 2, SOLID), "")])
    chain(c, 2 * PANEL_H, "3. Por filas: fila 2 de C = fila 2 de A · B",
          [(A, row_marks(1, 3, WARM), "·"), (B, all_cells(3, 2, ACCENT), "="),
           (prod, row_marks(1, 2, SOLID), "")])
    last = len(B) - 1
    layers: list[tuple[Grid, Marks, str]] = [
        (outer(A, B, k), all_cells(2, 2, ACCENT) if k == 0 else {}, "=" if k == last else "+")
        for k in range(len(B))
    ]
    chain(c, 3 * PANEL_H, "4. Productos exteriores: C = suma de columna k de A · fila k de B",
          [*layers, (prod, all_cells(2, 2, SOLID), "")])
    return c.render()
