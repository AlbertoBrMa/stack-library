"""Capítulo 18: la red de enlaces de referencia, con la página colgante G y la trampa E-F."""

from typing import Final

from figures.dsa import Edge, draw_graph
from figures.la_eig_markov_model import DANGLING, LINKS, TRAP
from figures.style import ACCENT, WARM
from figures.svg import Canvas

WIDTH: Final = 620.0
HEIGHT: Final = 330.0
R: Final = 22.0
NODES: Final = {
    "A": (80.0, 80.0), "B": (250.0, 80.0), "C": (80.0, 250.0), "D": (250.0, 250.0),
    "E": (420.0, 80.0), "F": (560.0, 80.0), "G": (420.0, 280.0),
}
MUTUAL_BEND: Final = 14.0


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    edges = [
        Edge(origin, target, directed=True,
             bend=MUTUAL_BEND if origin in LINKS[target] else 0.0)
        for origin, targets in LINKS.items() for target in targets
    ]
    tones = dict.fromkeys(TRAP, ACCENT) | {DANGLING: WARM}
    draw_graph(c, NODES, edges, tones=tones, r=R)
    return c.render()
