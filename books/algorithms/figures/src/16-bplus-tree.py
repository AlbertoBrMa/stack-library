"""Capítulo 16: un B+tree de dos niveles con las hojas enlazadas."""

import itertools

from figures.dsa_trees import KEY_H, KeyNode, draw_multiway, multiway_layout, view_title
from figures.style import ACCENT, BLUE
from figures.svg import Canvas

GAP = 44
TOP = 30


def draw() -> str:
    leaves = [KeyNode(k, tone=ACCENT) for k in (["5", "10", "15"], ["20", "25", "30"],
                                                 ["40", "45", "50"])]
    root = KeyNode(["20", "40"], leaves)
    items = multiway_layout(root, node_gap=GAP)
    width = max(p.x + p.node.width for p in items)
    total = width + 60
    c = Canvas(total, TOP + 70 + KEY_H + 70)
    left = (total - width) / 2
    draw_multiway(c, root, left, TOP, node_gap=GAP)
    placed = [p for p in items if not p.node.children]
    y = TOP + 70 + KEY_H / 2
    for a, b in itertools.pairwise(placed):
        c.arrow([(left + a.x + a.node.width + 2, y), (left + b.x - 2, y)], color=BLUE)
    view_title(c, total / 2, TOP + 70 + KEY_H + 34,
            "solo las hojas (azul) guardan datos; los enlaces permiten recorrer rangos")
    return c.render()
