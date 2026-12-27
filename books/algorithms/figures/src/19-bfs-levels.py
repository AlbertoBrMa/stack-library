"""Capítulo 19: el BFS desde A, con los vértices colocados por capas."""

from figures.dsa import FAINT, Edge, draw_graph
from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

COL = 90
X0 = 40
NODES = {"A": (X0, 100), "B": (X0 + COL, 50), "C": (X0 + COL, 150), "D": (X0 + 2 * COL, 100),
         "E": (X0 + 3 * COL, 100), "F": (X0 + 4 * COL, 100), "G": (530, 60), "H": (530, 150)}
TREE = [("A", "B"), ("A", "C"), ("B", "D"), ("D", "E"), ("E", "F")]


def draw() -> str:
    c = Canvas(580, 210)
    for level in range(5):
        c.text(X0 + level * COL, 16, f"distancia {level}",
               TextStyle(size=SMALL_SIZE, color=MUTE))
    edges = [Edge(a, b, color=BLUE, width=3) for a, b in TREE]
    edges.append(Edge("C", "D", color=INK, dashed=True))
    edges.append(Edge("G", "H", color=MUTE))
    tones = {v: ACCENT for v in "ABCDEF"} | {"G": FAINT, "H": FAINT}
    draw_graph(c, NODES, edges, tones=tones)
    c.text(530, 190, "no alcanzable", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
