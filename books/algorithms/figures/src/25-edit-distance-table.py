"""Capítulo 25: la tabla de la distancia de edición de «casa» a «cosas»."""

from figures.dsa_tech import dp_table
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

A, B = "casa", "cosas"


def table() -> list[list[int]]:
    d = [[i + j if i * j == 0 else 0 for j in range(len(B) + 1)] for i in range(len(A) + 1)]
    for i in range(1, len(A) + 1):
        for j in range(1, len(B) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1,
                          d[i - 1][j - 1] + (A[i - 1] != B[j - 1]))
    return d


def path(d: list[list[int]]) -> set[tuple[int, int]]:
    i, j, cells = len(A), len(B), {(len(A), len(B))}
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (A[i - 1] != B[j - 1]):
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
        cells.add((i, j))
    return cells


def draw() -> str:
    d = table()
    c = Canvas(330, 250)
    dp_table(c, 70, 50, ["ε", *A], ["ε", *B], [[str(x) for x in row] for row in d],
             highlight=path(d), cell_w=40, cell_h=32)
    c.text(70 + 6 * 40, 50 + 5 * 32 + 24, "ε: cadena vacía; azul: camino",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
