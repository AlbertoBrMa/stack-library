"""Capítulo 4: el grafo de la red de referencia y el patrón de su Ybus."""

from figures.dsa import Edge, draw_graph
from figures.grid_basics import matrix_pattern, pattern_from_edges
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

NAMES = ("N1", "N2", "N3", "N4", "N5", "G1", "G3")
BRANCHES = ((0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 4), (0, 5), (2, 6))
POSITIONS = {"G1": (50.0, 50.0), "N1": (50.0, 140.0), "N3": (220.0, 140.0),
             "G3": (220.0, 50.0), "N2": (50.0, 250.0), "N4": (160.0, 250.0),
             "N5": (270.0, 250.0)}


def draw() -> str:
    c = Canvas(640, 320)
    edges = [Edge(NAMES[i], NAMES[j]) for i, j in BRANCHES]
    draw_graph(c, POSITIONS, edges, r=17)
    cells = pattern_from_edges(len(NAMES), BRANCHES)
    _, bottom = matrix_pattern(c, 390, 50, cells, NAMES, cell=30)
    nonzero = sum(1 for row in cells for k in row if k)
    c.text(390 + 105, bottom + 22, f"{nonzero} no nulos de {len(NAMES) ** 2}",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
