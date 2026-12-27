"""Capítulo 13: el árbol de la expresión (3 + 4 * x) - 10 / 2."""

from figures.dsa import Node, draw_tree, tree_size
from figures.style import ACCENT
from figures.svg import Canvas


def op(symbol: str, left: Node, right: Node) -> Node:
    return Node(symbol, [left, right], tone=ACCENT)


def draw() -> str:
    times = op("\N{MULTIPLICATION SIGN}", Node("4"), Node("x"))
    root = op("\N{MINUS SIGN}", op("+", Node("3"), times), op("/", Node("10"), Node("2")))
    width, height = tree_size(root, leaf_gap=52)
    c = Canvas(width + 60, height + 60)
    draw_tree(c, root, 30, 30, leaf_gap=52)
    return c.render()
