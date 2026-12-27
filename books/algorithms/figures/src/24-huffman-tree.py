"""Capítulo 24: el árbol de Huffman de «abracadabra»."""

from figures.dsa import Node, draw_tree, tree_layout, tree_size
from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

CODES = {"a": "0", "c": "100", "d": "101", "b": "110", "r": "111"}
X0, Y0, R = 50, 35, 20


def leaf(symbol: str, freq: int, edge: str) -> Node:
    return Node(f"{symbol}:{freq}", tone=ACCENT, edge_label=edge)


def draw() -> str:
    root = Node("11", [
        leaf("a", 5, "0"),
        Node("6", [
            Node("2", [leaf("c", 1, "0"), leaf("d", 1, "1")], edge_label="0"),
            Node("4", [leaf("b", 2, "0"), leaf("r", 2, "1")], edge_label="1"),
        ], edge_label="1"),
    ])
    gaps = {"leaf_gap": 80, "level_gap": 70}
    width, height = tree_size(root, **gaps)
    c = Canvas(width + 100, height + 100)
    draw_tree(c, root, X0, Y0, r=R, **gaps)
    code_style = TextStyle(size=SMALL_SIZE, mono=True, color=BLUE, weight="600")
    for p in tree_layout(root, **gaps):
        if not p.node.children:
            c.text(X0 + p.x, Y0 + p.y + R + 14, CODES[p.node.label[0]], code_style)
    c.text(width + 90, height + 92, "bajo cada hoja: su código",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
