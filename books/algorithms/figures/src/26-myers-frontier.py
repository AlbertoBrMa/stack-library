"""Capítulo 26: diagonales k y frentes de cada nivel d del algoritmo de Myers."""

from figures.dsa_tech import edit_graph, frontier, myers_levels, myers_path
from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

A, B = "ABCABBA", "CBABAC"
STEP = 54


def draw() -> str:
    c = Canvas(520, 480)
    g = edit_graph(c, 60, 60, A, B, step=STEP)
    n, m = len(A), len(B)
    for k in range(-m, n + 1):
        x0, y0 = max(0, k), max(0, -k)
        length = min(n - x0, m - y0)
        if length <= 0:
            continue
        c.line([g.at(x0, y0), g.at(x0 + length, y0 + length)], color=MUTE, width=1, dashed=True)
        lx, ly = g.at(x0 + length, y0 + length)
        c.text(lx + 10, ly + 10, f"k={k}", TextStyle(size=SMALL_SIZE, color=MUTE,
                                                      anchor="start"))
    on_path = set(myers_path(A, B))
    levels = myers_levels(A, B)
    for d in range(len(levels)):
        for k, x in frontier(levels, d).items():
            y = x - k
            if x > n or y > m or y < 0:
                continue
            hot = (x, y) in on_path
            c.circle(*g.at(x, y), 10, fill=BLUE if hot else BG, stroke=BLUE if hot else INK)
            c.text(*g.at(x, y), str(d), TextStyle(size=SMALL_SIZE, mono=True,
                                                  color=BG if hot else INK, weight="600"))
    return c.render()
