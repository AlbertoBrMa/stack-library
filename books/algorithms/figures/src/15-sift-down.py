"""Capítulo 15: sacar el mínimo; el último elemento ocupa la raíz y baja por el hijo menor."""

from figures.dsa import Node, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import ACCENT, PLAIN, WARM, Tone
from figures.svg import Canvas

STEPS = [
    (["7", "5", "3", "9", "6", "8", "4", "15", "11"], 0,
     "1. el último (7) ocupa la raíz; su hijo menor es 3"),
    (["3", "5", "7", "9", "6", "8", "4", "15", "11"], 2,
     "2. se intercambia con 3; ahora su hijo menor es 4"),
    (["3", "5", "4", "9", "6", "8", "7", "15", "11"], 6,
     "3. se intercambia con 4: es una hoja y el orden vuelve a cumplirse"),
]
GAPS = {"leaf_gap": 44.0, "level_gap": 52.0}


def build(values: list[str], i: int, moving: int, child: int) -> Node:
    kids = [build(values, j, moving, child) if j < len(values) else None
            for j in (2 * i + 1, 2 * i + 2)]
    children = kids if any(k is not None for k in kids) else []
    tone: Tone = WARM if i == moving else ACCENT if i == child else PLAIN
    return Node(values[i], children, tone=tone)


def draw() -> str:
    width = 480
    trees = []
    for values, moving, text in STEPS:
        smaller = min((j for j in (2 * moving + 1, 2 * moving + 2) if j < len(values)),
                      key=lambda j: int(values[j]), default=-1)
        trees.append((build(values, 0, moving, smaller), text))
    tw, th = tree_size(trees[0][0], **GAPS)
    block = th + 80
    c = Canvas(width, block * len(trees) + 10)
    for k, (root, text) in enumerate(trees):
        top = k * block
        view_title(c, width / 2, top + 14, text)
        draw_tree(c, root, (width - tw) / 2, top + 44, **GAPS)
    return c.render()
