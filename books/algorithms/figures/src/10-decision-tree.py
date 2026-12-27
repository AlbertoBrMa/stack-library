"""Capítulo 10: árbol de decisión de la ordenación por inserción con tres elementos a, b, c."""

from figures.dsa import Node, draw_tree, tree_size
from figures.style import ACCENT, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

LEAF_GAP = 74
LEVEL_GAP = 78


def leaf(order: str, side: str) -> Node:
    return Node(order, tone=ACCENT, edge_label=side)


def question(label: str, side: str, no: Node, yes: Node) -> Node:
    return Node(label, [no, yes], edge_label=side)


ROOT = Node("b<a", [
    question("c<b", "no", leaf("abc", "no"),
             question("c<a", "sí", leaf("acb", "no"), leaf("cab", "sí"))),
    question("c<a", "sí", leaf("bac", "no"),
             question("c<b", "sí", leaf("bca", "no"), leaf("cba", "sí"))),
])


def draw() -> str:
    width, height = tree_size(ROOT, leaf_gap=LEAF_GAP, level_gap=LEVEL_GAP)
    left, top = 40, 30
    c = Canvas(width + 2 * left, height + top + 60)
    draw_tree(c, ROOT, left, top, r=20, leaf_gap=LEAF_GAP, level_gap=LEVEL_GAP)
    note = "a la izquierda, «no»; a la derecha, «sí»; las hojas son el orden final"
    c.text((width + 2 * left) / 2, height + top + 45, note, TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
