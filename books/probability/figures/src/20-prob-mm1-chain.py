"""Capítulo 20: el diagrama de estados de la M/M/1, un proceso de nacimiento y muerte."""

import itertools
from typing import Final

from figures.dsa import Edge, draw_graph
from figures.style import BLUE, MUTED, YEL
from figures.svg import Canvas

SPACING: Final = 120
LEFT: Final = 60
Y: Final = 65
BEND: Final = 22
STATES: Final = ("0", "1", "2", "3", "…")


def draw() -> str:
    c = Canvas(620, 130)
    nodes = {name: (LEFT + k * SPACING, Y) for k, name in enumerate(STATES)}
    edges = []
    for a, b in itertools.pairwise(STATES):
        edges.append(Edge(a, b, "λ", directed=True, color=BLUE, bend=-BEND))
        edges.append(Edge(b, a, "μ", directed=True, color=YEL, bend=-BEND))
    draw_graph(c, nodes, edges, tones={"…": MUTED})
    return c.render()
