"""Capítulo 13: un árbol general y su representación hijo izquierdo, hermano derecho."""

from figures.dsa import Node, draw_tree, node_circle, tree_size
from figures.dsa_trees import view_title
from figures.style import BLUE, YEL
from figures.svg import Canvas, Point, shorten

R = 17
STEP = 70
LCRS: dict[str, Point] = {
    "A": (0, 0), "B": (0, 1), "C": (1, 1), "D": (2, 1),
    "E": (0, 2), "F": (1, 2), "G": (2, 2),
}
FIRST = [("A", "B"), ("B", "E"), ("D", "G")]
NEXT = [("B", "C"), ("C", "D"), ("E", "F")]


def draw() -> str:
    general = Node("A", [Node("B", [Node("E"), Node("F")]), Node("C"), Node("D", [Node("G")])])
    width, height = tree_size(general)
    c = Canvas(420, 420)
    view_title(c, 210, 16, "árbol general")
    draw_tree(c, general, (420 - width) / 2, 48)
    top = 48 + height + 80
    view_title(c, 210, top - 34, "primer hijo (↓, azul) y siguiente hermano (→, amarillo)")
    left = 210 - STEP

    def at(name: str) -> Point:
        col, row = LCRS[name]
        return (left + col * STEP, top + row * STEP)

    for links, color in ((FIRST, BLUE), (NEXT, YEL)):
        for a, b in links:
            pa, pb = at(a), at(b)
            c.arrow([shorten(pa, pb, R), shorten(pb, pa, R)], color=color)
    for name in LCRS:
        node_circle(c, *at(name), name)
    return c.render()
