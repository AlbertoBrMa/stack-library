"""Capítulo 21: el grafo de las oficinas y su árbol de expansión mínima."""

from figures.dsa import Edge, draw_graph
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

NODES = {"A": (50, 50), "B": (200, 50), "C": (350, 50), "D": (110, 170),
         "E": (280, 170), "F": (150, 290), "G": (380, 290)}
EDGES = [("A", "B", 7), ("A", "D", 5), ("B", "C", 8), ("B", "D", 9), ("B", "E", 7),
         ("C", "E", 5), ("D", "E", 15), ("D", "F", 6), ("E", "F", 8), ("E", "G", 9),
         ("F", "G", 11)]
TREE = {("A", "D"), ("C", "E"), ("D", "F"), ("A", "B"), ("B", "E"), ("E", "G")}


def draw() -> str:
    c = Canvas(440, 340)
    edges = [Edge(a, b, str(w), color=BLUE if (a, b) in TREE else INK,
                  width=3 if (a, b) in TREE else 1.5) for a, b, w in EDGES]
    draw_graph(c, NODES, edges)
    c.text(430, 330, "gruesas: MST, peso 39",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
