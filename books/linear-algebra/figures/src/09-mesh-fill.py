"""Capítulo 9: relleno de la LU de una rejilla de 6 por 6 nodos en orden natural y de grado mínimo.

Cada matriz se dibuja con las filas y las columnas en el orden de eliminación, que es como queda
la matriz que se factoriza de verdad.
"""

from collections.abc import Sequence

from figures.la_sys import pattern
from figures.la_sys_sparse import Edge, fill_edges, grid_edges, minimum_degree
from figures.style import ACCENT, MUTE, MUTED, SMALL_SIZE, SOLID, THIN, WARM, Tone
from figures.svg import Canvas, TextStyle

SIDE = 6
N = SIDE * SIDE
CELL = 8.0
PANEL = N * CELL
MARGIN = 20
GAP = 60
TOP = 34
TITLE = TextStyle(weight="600")
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)


def _tones(edges: Sequence[Edge], order: Sequence[int]) -> list[list[Tone | None]]:
    position = {node: k for k, node in enumerate(order)}
    tones: list[list[Tone | None]] = [[SOLID if i == j else None for j in range(N)]
                                      for i in range(N)]
    fill = fill_edges(N, edges, order)
    for pairs, tone in ((edges, ACCENT), (sorted(fill), WARM)):
        for a, b in pairs:
            i, j = position[a], position[b]
            tones[i][j] = tones[j][i] = tone
    return tones


def draw() -> str:
    edges = grid_edges(SIDE)
    orders = ((list(range(N)), "orden natural (por filas)"),
              (minimum_degree(N, edges), "grado mínimo"))
    c = Canvas(2 * MARGIN + 2 * PANEL + GAP, TOP + PANEL + 40)
    for k, (order, title) in enumerate(orders):
        x = MARGIN + k * (PANEL + GAP)
        c.text(x + PANEL / 2, TOP - 16, title, TITLE)
        c.rect(x - 2, TOP - 2, PANEL + 4, PANEL + 4, tone=MUTED, radius=2, width=THIN)
        pattern(c, x, TOP, _tones(edges, order), cell=CELL, zeros=False)
        filled = 2 * len(fill_edges(N, edges, order))
        c.text(x + PANEL / 2, TOP + PANEL + 22, f"{filled} casillas de relleno", NOTE)
    return c.render()
