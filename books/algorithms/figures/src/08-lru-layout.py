"""Capítulo 8: la caché LRU, un dict de clave a nodo y una lista doble circular con raíz."""

from figures.dsa_linear import LINK_GAP, NODE_H, linked_list, node_width, part_label
from figures.style import INK, MUTE, PLAIN, SMALL_SIZE
from figures.svg import Canvas, TextStyle

VALUE_W = 64
LIST_X, LIST_Y = 60, 60
NODES = ["eva: 3", "ana: 1", "luis: 2"]          # de la más reciente a la menos
DICT_Y = 168


def draw() -> str:
    c = Canvas(640, 230)
    linked_list(c, LIST_X, LIST_Y, NODES, doubly=True, sentinel=True, value_w=VALUE_W)
    w = node_width(doubly=True, value_w=VALUE_W)
    step = w + LINK_GAP
    part_label(c, LIST_X + w / 2, LIST_Y - 34, "raíz (centinela)", anchor="middle")
    part_label(c, LIST_X + step + w / 2, LIST_Y - 34, "más reciente", anchor="middle")
    part_label(c, LIST_X + 3 * step + w / 2, LIST_Y - 34, "menos reciente", anchor="middle")
    c.text(LIST_X - 30, DICT_Y + NODE_H / 2, "dict", TextStyle(size=SMALL_SIZE, color=MUTE,
                                                               anchor="middle", mono=True))
    for i, label in enumerate(NODES, start=1):
        key = label.split(":")[0]
        cx = LIST_X + i * step + w / 2
        c.rect(cx - 30, DICT_Y, 60, NODE_H, tone=PLAIN, radius=0)
        c.text(cx, DICT_Y + NODE_H / 2, f"'{key}'", TextStyle(mono=True, size=SMALL_SIZE))
        c.arrow([(cx, DICT_Y), (cx, LIST_Y + NODE_H + 3)], color=INK)
    return c.render()
