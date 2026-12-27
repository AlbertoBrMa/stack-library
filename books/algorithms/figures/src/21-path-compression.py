"""Capítulo 21: una cadena antes y después de find(0) con compresión de caminos."""

from figures.dsa import Edge, draw_graph
from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

GAP = 80
TITLE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def draw() -> str:
    c = Canvas(500, 300)
    c.text(10, 16, "antes: find(0) recorre la cadena", TITLE)
    before = {str(i): (40 + i * GAP, 60) for i in range(6)}
    chain = [Edge(str(i), str(i + 1), directed=True, color=BLUE, width=2.5) for i in range(5)]
    tones = {"5": ACCENT, "0": WARM}
    draw_graph(c, before, chain, tones=tones)
    c.text(10, 126, "después: todos apuntan a la raíz", TITLE)
    # Los cinco hijos repartidos bajo la raíz, a 90 px uno de otro.
    after = {"5": (240, 170)} | {str(i): (60 + i * 90, 260) for i in range(5)}
    draw_graph(c, after, [Edge(str(i), "5", directed=True) for i in range(5)], tones=tones)
    return c.render()
