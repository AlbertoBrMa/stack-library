"""Capítulo 25: el árbol de llamadas de fib(5), con los cálculos repetidos destacados."""

from figures.dsa import Node, draw_tree, tree_size
from figures.style import MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

BASE = 2


def calls(n: int, seen: set[int]) -> Node:
    repeated = n in seen
    seen.add(n)
    children: list[Node | None] = [] if n < BASE else [calls(n - 1, seen), calls(n - 2, seen)]
    return Node(f"f{n}", children, tone=WARM if repeated else PLAIN)


def draw() -> str:
    root = calls(5, set())
    gaps = {"leaf_gap": 52, "level_gap": 60}
    width, height = tree_size(root, **gaps)
    c = Canvas(width + 60, height + 80)
    draw_tree(c, root, 30, 30, r=18, **gaps)
    c.text(width + 50, height + 70, "amarillo: cálculo ya hecho antes (fN = fib(N))",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
