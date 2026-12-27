"""Capítulo 25: la tabla de la mochila 0/1 y su camino de reconstrucción."""

from figures.dsa_tech import dp_table
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

OBJECTS = [(1, 1), (3, 4), (4, 5), (5, 7)]
CAPACITY = 7


def table() -> list[list[int]]:
    rows = [[0] * (CAPACITY + 1)]
    for weight, value in OBJECTS:
        prev = rows[-1]
        rows.append([max(prev[c], prev[c - weight] + value) if c >= weight else prev[c]
                     for c in range(CAPACITY + 1)])
    return rows


def path(rows: list[list[int]]) -> set[tuple[int, int]]:
    cells, c = set(), CAPACITY
    for i in range(len(OBJECTS), 0, -1):
        cells.add((i, c))
        if rows[i][c] != rows[i - 1][c]:
            c -= OBJECTS[i - 1][0]
    cells.add((0, c))
    return cells


def draw() -> str:
    rows = table()
    c = Canvas(470, 260)
    heads = ["ninguno"] + [f"({w}, {v})" for w, v in OBJECTS]
    dp_table(c, 150, 50, [], [str(k) for k in range(CAPACITY + 1)],
             [[str(x) for x in row] for row in rows], highlight=path(rows), cell_w=36)
    for i, head in enumerate(heads):
        c.text(140, 50 + (i + 0.5) * 28, head,
               TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="end"))
    c.text(150 + 4 * 36, 18, "capacidad", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(140, 18, "objeto (peso, valor)",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    c.text(150 + 8 * 36, 50 + 5 * 28 + 24, "azul: camino de reconstrucción",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
