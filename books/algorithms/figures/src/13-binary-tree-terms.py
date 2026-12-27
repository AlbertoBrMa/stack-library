"""Capítulo 13: el árbol binario de ejemplo, con raíz, hojas y profundidades."""

from figures.dsa import Node, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import ACCENT, MUTE, WARM
from figures.svg import Canvas

LEFT = 150
TOP = 34


def example() -> Node:
    a, c, e, h = (Node(x, tone=WARM) for x in "ACEH")
    return Node("F", [
        Node("B", [a, Node("D", [c, e])]),
        Node("G", [None, Node("I", [h, None])]),
    ], tone=ACCENT, note="raíz")


def draw() -> str:
    root = example()
    width, height = tree_size(root)
    c = Canvas(LEFT + width + 60, TOP + height + 40)
    draw_tree(c, root, LEFT, TOP)
    for depth in range(4):
        y = TOP + depth * 62
        view_title(c, 16, y, f"profundidad {depth}", anchor="start")
        c.line([(110, y), (LEFT - 24, y)], color=MUTE, width=1, dashed=True)
    view_title(c, LEFT + width / 2, TOP + height + 30, "hojas en amarillo · altura del árbol: 3")
    return c.render()
