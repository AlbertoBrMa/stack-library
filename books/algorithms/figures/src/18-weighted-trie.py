"""Capítulo 18: un trie con pesos; cada nodo muestra el mayor peso de su subárbol."""

from figures.dsa import Node, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import ACCENT, PLAIN
from figures.svg import Canvas


def n(edge: str, best: int, children: list[Node | None] | None = None, weight: int = 0) -> Node:
    label = f"{edge} · peso {weight}" if weight else edge
    return Node(str(best), children or [], tone=ACCENT if weight else PLAIN, edge_label=label)


def draw() -> str:
    colas = n("s", 6, weight=6)
    cola = n("a", 6, [colas], weight=6)
    col = n("l", 6, [cola], weight=2)
    como = n("m", 9, [n("o", 9, weight=9)])
    con = n("n", 1, weight=1)
    co = n("o", 9, [col, como, con])
    sal = n("s", 4, [n("a", 4, [n("l", 4, weight=4)])])
    root = Node("9", [n("c", 9, [co]), sal])
    gaps = {"leaf_gap": 96.0, "level_gap": 58.0}
    width, height = tree_size(root, **gaps)
    total = width + 150
    c = Canvas(total, height + 76)
    draw_tree(c, root, 50, 26, **gaps)
    view_title(c, total / 2, height + 62,
            "en cada nodo, su «mejor»; en azul, donde termina una palabra")
    return c.render()
