"""Capítulo 28: un movimiento 2-opt quita dos aristas cruzadas e invierte el tramo."""

import math

from figures.dsa import Edge, draw_graph
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, Point, TextStyle

NAMES = "ABCDEF"


def hexagon(cx: float, cy: float, r: float) -> dict[str, Point]:
    return {n: (cx + r * math.cos(math.pi / 3 * i - math.pi / 2 - math.pi / 6),
                cy + r * math.sin(math.pi / 3 * i - math.pi / 2 - math.pi / 6))
            for i, n in enumerate(NAMES)}


def tour(order: str, hot: set[frozenset[str]], color: str) -> list[Edge]:
    pairs = [(order[i], order[(i + 1) % len(order)]) for i in range(len(order))]
    return [Edge(a, b, color=color if frozenset((a, b)) in hot else INK,
                 width=3.5 if frozenset((a, b)) in hot else 1.5) for a, b in pairs]


def draw() -> str:
    c = Canvas(560, 300)
    before = tour("ABEDCF", {frozenset("BE"), frozenset("CF")}, YEL)
    after = tour("ABCDEF", {frozenset("BC"), frozenset("EF")}, BLUE)
    draw_graph(c, hexagon(140, 140, 95), before)
    draw_graph(c, hexagon(420, 140, 95), after)
    c.arrow([(255, 140), (305, 140)], color=MUTE)
    note = TextStyle(size=SMALL_SIZE, color=MUTE)
    c.text(140, 275, "antes: A B E D C F", note)
    c.text(420, 275, "después: A B C D E F (tramo E D C invertido)", note)
    return c.render()
