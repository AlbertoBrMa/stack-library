"""Capítulo 15: un montículo de mínimos como árbol y como array."""

from figures.dsa import Node, array_row, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import ACCENT, PLAIN
from figures.svg import Canvas

HEAP = ["2", "5", "3", "9", "6", "8", "4", "15", "11", "7"]


def build(i: int) -> Node:
    kids = [build(j) if j < len(HEAP) else None for j in (2 * i + 1, 2 * i + 2)]
    children = kids if any(k is not None for k in kids) else []
    return Node(HEAP[i], children, tone=ACCENT if i == 0 else PLAIN, note=str(i))


def draw() -> str:
    root = build(0)
    width, height = tree_size(root, leaf_gap=50)
    cells = len(HEAP) * 44
    total = max(width + 80, cells + 40)
    c = Canvas(total, 30 + height + 140)
    draw_tree(c, root, (total - width) / 2, 30, leaf_gap=50)
    y = 30 + height + 60
    array_row(c, (total - cells) / 2, y, HEAP, cell_w=44, tones={0: ACCENT})
    view_title(c, total / 2, y + 62, "cada padre ≤ sus hijos: el mínimo está en la casilla 0")
    return c.render()
