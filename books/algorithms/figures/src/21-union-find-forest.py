"""Capítulo 21: los grupos de union-find como bosque de punteros al padre y como array."""

from figures.dsa import Edge, array_row, draw_graph
from figures.style import ACCENT, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

PARENT = [1, 3, 3, 3, 5, 5, 6, 7]
NODES = {"3": (110, 40), "1": (70, 120), "2": (150, 120), "0": (70, 200),
         "5": (290, 40), "4": (290, 120), "6": (400, 40), "7": (480, 40)}
ROOTS = [i for i, p in enumerate(PARENT) if p == i]
ARRAY_X, ARRAY_Y = 120, 280


def draw() -> str:
    c = Canvas(520, 340)
    edges = [Edge(str(i), str(p), directed=True) for i, p in enumerate(PARENT) if p != i]
    draw_graph(c, NODES, edges, tones={str(r): ACCENT for r in ROOTS})
    c.text(ARRAY_X - 14, ARRAY_Y + 17, "padre",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    array_row(c, ARRAY_X, ARRAY_Y, [str(p) for p in PARENT], tones=dict.fromkeys(ROOTS, ACCENT))
    return c.render()
