"""Capítulo 17: un trie con las palabras col, cola, colas, como y con."""

from figures.dsa import Node, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import ACCENT
from figures.svg import Canvas

R = 13


def node(edge: str, children: list[Node | None] | None = None, *, end: str = "") -> Node:
    return Node(end, children or [], tone=ACCENT if end else Node("").tone, edge_label=edge)


def draw() -> str:
    colas = node("s", end="✓")
    cola = node("a", [colas], end="✓")
    col = node("l", [cola], end="✓")
    como = node("m", [node("o", end="✓")])
    con = node("n", end="✓")
    root = Node("", [node("c", [node("o", [col, como, con])])])
    gaps = {"leaf_gap": 60.0, "level_gap": 56.0}
    width, height = tree_size(root, **gaps)
    c = Canvas(width + 120, height + 70)
    draw_tree(c, root, 60, 24, r=R, **gaps)
    view_title(c, (width + 120) / 2, height + 56, "✓ en azul: aquí termina una palabra")
    return c.render()
