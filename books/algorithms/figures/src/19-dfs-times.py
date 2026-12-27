"""Capítulo 19: el DFS desde A, con los instantes de entrada y salida de cada vértice."""

from figures.dsa import Edge, draw_graph
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

NODES = {"A": (60, 60), "B": (200, 60), "C": (60, 190), "D": (200, 190),
         "E": (340, 190), "F": (480, 190)}
TIMES = {"A": "0/11", "B": "1/10", "C": "3/4", "D": "2/9", "E": "5/8", "F": "6/7"}
TREE = [("A", "B"), ("B", "D"), ("D", "C"), ("D", "E"), ("E", "F")]
LOWER_ROW = 100
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True)


def draw() -> str:
    c = Canvas(540, 250)
    edges = [Edge(a, b, color=BLUE, width=3) for a, b in TREE]
    edges.append(Edge("A", "C", color=INK, dashed=True))
    draw_graph(c, NODES, edges)
    for v, (x, y) in NODES.items():
        below = y > LOWER_ROW
        c.text(x, y + (34 if below else -32), TIMES[v], NOTE)
    c.text(520, 40, "entrada/salida", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
