"""Capítulo 20: el grafo con pesos del capítulo y su árbol de caminos mínimos desde S."""

from figures.dsa import Edge, draw_graph
from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

NODES = {"S": (50, 130), "A": (150, 50), "B": (150, 210), "C": (330, 130),
         "D": (330, 270), "T": (470, 200)}
EDGES = [("S", "A", 1), ("S", "B", 4), ("S", "C", 9), ("A", "B", 2), ("A", "C", 6),
         ("B", "C", 3), ("B", "D", 5), ("C", "T", 2), ("D", "T", 1)]
TREE = {("S", "A"), ("A", "B"), ("B", "C"), ("B", "D"), ("C", "T")}
DIST = {"S": 0, "A": 1, "B": 3, "C": 6, "D": 8, "T": 8}
# Dónde va la distancia de cada vértice, respecto a su centro.
OFFSET = {"S": (0, -32), "A": (0, -32), "B": (-30, 22), "C": (0, -32), "D": (-38, 24),
          "T": (0, -32)}
NOTE = TextStyle(size=SMALL_SIZE, color=BLUE, mono=True, weight="600")


def draw() -> str:
    c = Canvas(520, 320)
    edges = []
    for a, b, w in EDGES:
        on_tree = (a, b) in TREE
        bend = 34 if (a, b) == ("S", "C") else 0
        edges.append(Edge(a, b, str(w), directed=True, color=BLUE if on_tree else INK,
                          width=3 if on_tree else 1.5, bend=bend))
    tones = {v: ACCENT for v in NODES} | {"S": WARM}
    draw_graph(c, NODES, edges, tones=tones)
    for v, (x, y) in NODES.items():
        dx, dy = OFFSET[v]
        c.text(x + dx, y + dy, f"d={DIST[v]}", NOTE)
    c.text(510, 20, "gruesas: árbol de caminos mínimos",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
