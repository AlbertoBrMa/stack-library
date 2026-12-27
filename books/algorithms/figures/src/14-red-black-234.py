"""Capítulo 14: un árbol 2-3-4 y el árbol rojo-negro que lo codifica."""

from figures.dsa import Node, draw_tree, tree_size
from figures.dsa_trees import KeyNode, draw_multiway, multiway_size, view_title
from figures.style import WARM
from figures.svg import Canvas

WIDTH = 460


def red(label: str, children: list[Node | None] | None = None) -> Node:
    return Node(label, children or [], tone=WARM)


def draw() -> str:
    two34 = KeyNode(["10", "20"], [KeyNode(["5"]), KeyNode(["12", "15", "17"]),
                                   KeyNode(["25", "30"])])
    mw, mh = multiway_size(two34, node_gap=30)
    rb = Node("20", [
        red("10", [Node("5"), Node("15", [red("12"), red("17")])]),
        Node("30", [red("25"), None]),
    ])
    rw, rh = tree_size(rb, leaf_gap=50)
    top2 = 40 + mh + 80
    c = Canvas(WIDTH, top2 + rh + 40)
    view_title(c, WIDTH / 2, 14, "árbol 2-3-4: todas las hojas a la misma profundidad")
    draw_multiway(c, two34, (WIDTH - mw) / 2, 36, node_gap=30)
    view_title(c, WIDTH / 2, top2 - 36, "rojo-negro: rojos en amarillo, negros en blanco")
    draw_tree(c, rb, (WIDTH - rw) / 2, top2, leaf_gap=50)
    return c.render()
