"""Capítulo 6: una lista simple terminada en None y una lista doble circular con centinela."""

from figures.dsa_linear import NODE_H, POINTER_W, linked_list, part_label
from figures.style import INK
from figures.svg import Canvas

SIMPLE_Y = 30
DOUBLE_Y = 150
LIST_X = 110


def draw() -> str:
    c = Canvas(600, 240)
    part_label(c, 20, SIMPLE_Y + NODE_H / 2, "cabeza")
    c.arrow([(70, SIMPLE_Y + NODE_H / 2), (LIST_X, SIMPLE_Y + NODE_H / 2)], color=INK)
    linked_list(c, LIST_X, SIMPLE_Y, ["3", "8", "1", "6"])
    linked_list(c, LIST_X - 30, DOUBLE_Y, ["3", "8", "1"], doubly=True, sentinel=True)
    part_label(c, LIST_X - 30 + POINTER_W + 22, DOUBLE_Y - 30, "centinela", anchor="middle")
    return c.render()
