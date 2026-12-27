"""Capítulo 4: árbol de llamadas de fib(5), con los subárboles repetidos destacados."""

from figures.dsa import Node, draw_tree, tree_size
from figures.style import ACCENT, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

LEAF_GAP = 44
LEVEL_GAP = 58
LEFT = 30
TOP = 26
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
R = 20


def calls(n: int, first: set[int]) -> Node:
    """La llamada fib(n); se destaca cada vez que repite un valor ya calculado."""
    tone = PLAIN if n not in first else WARM
    first.add(n)
    if n < 2:  # noqa: PLR2004 - los dos casos base de Fibonacci
        return Node(f"f{n}", tone=tone)
    left = calls(n - 1, first)
    right = calls(n - 2, first)
    return Node(f"f{n}", [left, right], tone=tone)


def draw() -> str:
    root = calls(5, set())
    root.tone = ACCENT
    width, height = tree_size(root, leaf_gap=LEAF_GAP, level_gap=LEVEL_GAP)
    c = Canvas(LEFT * 2 + width, TOP + height + 84)
    draw_tree(c, root, LEFT, TOP, r=R, leaf_gap=LEAF_GAP, level_gap=LEVEL_GAP)
    c.text(LEFT, TOP + height + 44, "fN es la llamada fib(N). En amarillo, las 9 llamadas", NOTE)
    c.text(LEFT, TOP + height + 62, "(de 15) que repiten un valor ya calculado.", NOTE)
    return c.render()
