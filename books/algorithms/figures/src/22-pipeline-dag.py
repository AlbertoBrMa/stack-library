"""Capítulo 22: el pipeline de despliegue como DAG, por niveles, con su camino crítico."""

from itertools import pairwise

from figures.dsa import Edge, draw_graph
from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

DEPS = {"instalar": [], "bd": [], "lint": ["instalar"], "tipos": ["instalar"],
        "tests": ["instalar", "bd"], "migrar": ["bd"],
        "imagen": ["lint", "tipos", "tests"], "desplegar": ["imagen", "migrar"]}
MINUTES = {"instalar": 2, "bd": 1, "lint": 1, "tipos": 3, "tests": 6, "migrar": 2,
           "imagen": 4, "desplegar": 1}
CRITICAL = ["instalar", "tests", "imagen", "desplegar"]
COL = [70, 230, 390, 540]
NODES = {"instalar": (COL[0], 150), "bd": (COL[0], 330), "lint": (COL[1], 50),
         "tipos": (COL[1], 150), "tests": (COL[1], 250), "migrar": (COL[1], 350),
         "imagen": (COL[2], 150), "desplegar": (COL[3], 250)}
R = 34
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    c = Canvas(600, 460)
    for i, x in enumerate(COL):
        c.text(x, 445, f"nivel {i}", NOTE)
    critical = set(pairwise(CRITICAL))
    edges = []
    for task, previous in DEPS.items():
        for p in previous:
            on = (p, task) in critical
            edges.append(Edge(p, task, directed=True, color=BLUE if on else INK,
                              width=3 if on else 1.5))
    draw_graph(c, NODES, edges, tones=dict.fromkeys(CRITICAL, ACCENT), r=R)
    for k, (x, y) in NODES.items():
        c.text(x, y + R + 11, f"{MINUTES[k]} min", NOTE)
    return c.render()
