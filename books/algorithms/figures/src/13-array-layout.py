"""Capítulo 13: un árbol completo guardado por niveles en un array."""

from figures.dsa import Node, array_row, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import ACCENT, PLAIN, WARM, Tone
from figures.svg import Canvas

VALUES = ["50", "30", "70", "20", "40", "60", "80", "10", "25", "35"]
TONES: dict[int, Tone] = {1: ACCENT, 3: WARM, 4: WARM}


def build(i: int) -> Node:
    kids = [build(j) if j < len(VALUES) else None for j in (2 * i + 1, 2 * i + 2)]
    children = kids if any(k is not None for k in kids) else []
    return Node(VALUES[i], children, tone=TONES.get(i, PLAIN), note=str(i))


def draw() -> str:
    root = build(0)
    width, height = tree_size(root, leaf_gap=50)
    cells = len(VALUES) * 44
    total = max(width + 80, cells + 40)
    c = Canvas(total, 30 + height + 150)
    draw_tree(c, root, (total - width) / 2, 30, leaf_gap=50)
    y = 30 + height + 60
    array_row(c, (total - cells) / 2, y, VALUES, cell_w=44, tones=TONES)
    rule = "hijos de i: 2i + 1 y 2i + 2 · padre de i: (i \N{MINUS SIGN} 1) // 2"
    view_title(c, total / 2, y + 66, rule)
    return c.render()
