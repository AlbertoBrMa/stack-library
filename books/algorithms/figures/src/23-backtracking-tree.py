"""Capítulo 23: el árbol de búsqueda de la vuelta atrás con el índice `atras`."""

from figures.dsa import Node, draw_tree
from figures.style import ACCENT, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

R = 27
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    fail = Node("d ✗", tone=WARM, note="==1.0 y >=2")
    ok = Node("d 2.0", tone=ACCENT, note="solución")
    left = Node("a 2.0", [Node("c 1.0", [fail], note="pide d>=2")],
                edge_label="1.º: pide d==1.0")
    right = Node("a 1.0", [Node("c 1.0", [ok], note="pide d>=2")],
                 edge_label="2.º: pide d>=1")
    root = Node("inicio", [left, right], tone=PLAIN)
    c = Canvas(520, 370)
    draw_tree(c, root, 110, 40, r=R, leaf_gap=280, level_gap=92)
    c.text(110, 350, "falla: vuelta atrás hasta a", NOTE)
    return c.render()
