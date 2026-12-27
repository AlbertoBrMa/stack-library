"""Capítulo 28: cobertura de vértices aproximada (emparejamiento) frente a la mínima."""

from figures.dsa import Edge, draw_graph
from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

EDGES = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4), (3, 5), (4, 5)]
MATCHING = {(0, 1), (2, 4), (3, 5)}
OPTIMAL = {"1", "2", "4", "5"}
LAYOUT = {0: (60, 70), 1: (170, 30), 2: (170, 110), 3: (300, 30), 4: (300, 110), 5: (410, 70)}


def nodes(dy: float) -> dict[str, Point]:
    return {str(k): (x + 40, y + dy) for k, (x, y) in LAYOUT.items()}


def draw() -> str:
    c = Canvas(560, 340)
    top = [Edge(str(a), str(b), color=BLUE if (a, b) in MATCHING else INK,
                width=4 if (a, b) in MATCHING else 1.5) for a, b in EDGES]
    draw_graph(c, nodes(20), top, tones=dict.fromkeys(map(str, range(6)), ACCENT))
    bottom = [Edge(str(a), str(b)) for a, b in EDGES]
    draw_graph(c, nodes(190), bottom, tones=dict.fromkeys(OPTIMAL, ACCENT))
    note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    c.text(10, 172, "aproximada: aristas 0-1, 2-4 y 3-5 y sus extremos (6 vértices)", note)
    c.text(10, 330, "mínima: 1, 2, 4 y 5 (4 vértices)", note)
    return c.render()
