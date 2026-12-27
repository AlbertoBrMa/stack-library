"""Capítulo 26: el grafo de edición de ABCABBA y CBABAC con el camino de Myers."""

from figures.dsa_tech import edit_graph, myers_path
from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

A, B = "ABCABBA", "CBABAC"


def draw() -> str:
    c = Canvas(500, 460)
    g = edit_graph(c, 60, 60, A, B, step=54, path=myers_path(A, B))
    c.text(*g.at(0, -0.95), "a →", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    c.text(*g.at(-0.75, -0.45), "b ↓", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="middle"))
    x, y = g.at(len(A), len(B))
    c.text(x, y + 22, "coste 5", TextStyle(size=SMALL_SIZE, color=BLUE, anchor="end"))
    c.text(*g.at(0, len(B) + 0.6),
           "→ borrar   ↓ insertar   ↘ igual (gratis)",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    return c.render()
