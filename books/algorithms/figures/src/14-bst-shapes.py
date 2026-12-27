"""Capítulo 14: las mismas claves en dos órdenes de llegada, un árbol perfecto y una cadena."""

from figures.dsa import Node, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import WARM
from figures.svg import Canvas

WIDTH = 520


def chain(n: int) -> Node:
    node = Node(str(n), tone=WARM)
    for k in range(n - 1, 0, -1):
        node = Node(str(k), [None, node], tone=WARM)
    return node


def draw() -> str:
    perfect = Node("4", [Node("2", [Node("1"), Node("3")]), Node("6", [Node("5"), Node("7")])])
    pw, ph = tree_size(perfect, leaf_gap=56)
    gaps = {"leaf_gap": 52.0, "level_gap": 40.0}
    cw, chh = tree_size(chain(7), **gaps)
    top2 = 40 + ph + 90
    c = Canvas(WIDTH, top2 + chh + 40)
    view_title(c, WIDTH / 2, 14, "orden 4, 2, 6, 1, 3, 5, 7: altura 2")
    draw_tree(c, perfect, (WIDTH - pw) / 2, 44, leaf_gap=56)
    view_title(c, WIDTH / 2, top2 - 30, "orden 1, 2, 3, 4, 5, 6, 7: altura 6, una lista enlazada")
    draw_tree(c, chain(7), (WIDTH - cw) / 2, top2, **gaps)
    return c.render()
