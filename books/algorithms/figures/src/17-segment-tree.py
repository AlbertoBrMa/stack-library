"""Capítulo 17: árbol de segmentos de sumas sobre ocho ventas."""

from figures.dsa import Node, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import ACCENT, PLAIN
from figures.svg import Canvas

SALES = [5, 3, 7, 2, 8, 6, 1, 4]
QUERY = ((2, 3), (4, 5))


def build(lo: int, hi: int) -> tuple[Node, int]:
    tone = ACCENT if (lo, hi) in QUERY else PLAIN
    if lo == hi:
        return Node(str(SALES[lo]), tone=tone, note=str(lo)), SALES[lo]
    mid = (lo + hi) // 2
    left, a = build(lo, mid)
    right, b = build(mid + 1, hi)
    return Node(str(a + b), [left, right], tone=tone), a + b


def draw() -> str:
    root, _ = build(0, 7)
    gaps = {"leaf_gap": 62.0, "level_gap": 66.0}
    width, height = tree_size(root, **gaps)
    total = width + 100
    c = Canvas(total, height + 80)
    draw_tree(c, root, 40, 30, **gaps)
    view_title(c, total / 2, height + 66,
               "suma de las posiciones 2 a 5 = 9 + 14 = 23 (nodos en azul)")
    return c.render()
