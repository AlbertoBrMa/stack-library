"""Capítulo 4: árbol de recursión de mergesort con n = 8 y el trabajo de cada nivel."""

from figures.dsa import FAINT, Node, draw_tree, tree_size
from figures.style import ACCENT, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

LEAF_GAP = 50
LEVEL_GAP = 62
LEFT = 30
TOP = 34
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
TIMES = "\N{MULTIPLICATION SIGN}"
LEVELS = [f"1 {TIMES} 8 = 8", f"2 {TIMES} 4 = 8", f"4 {TIMES} 2 = 8", "8 hojas: 0"]


def subtree(size: int) -> Node:
    """Una llamada de mergesort sobre `size` elementos; las hojas no fusionan nada."""
    if size == 1:
        return Node("1", tone=FAINT)
    return Node(str(size), [subtree(size // 2), subtree(size // 2)], tone=ACCENT)


def draw() -> str:
    root = subtree(8)
    width, height = tree_size(root, leaf_gap=LEAF_GAP, level_gap=LEVEL_GAP)
    c = Canvas(LEFT + width + 220, TOP + height + 70)
    draw_tree(c, root, LEFT, TOP, leaf_gap=LEAF_GAP, level_gap=LEVEL_GAP)
    x = LEFT + width + 40
    c.text(x, TOP - 26, "trabajo del nivel", NOTE)
    for level, text in enumerate(LEVELS):
        c.text(x, TOP + level * LEVEL_GAP, text, TextStyle(mono=True, anchor="start"))
    c.text(LEFT, TOP + height + 44, f"3 niveles con trabajo 8: 3 {TIMES} 8 = 24 = n log₂ n", NOTE)
    return c.render()
