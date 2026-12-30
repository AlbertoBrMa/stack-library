"""Capítulo 11: el puente de referencia como grafo dirigido, con sus tres mallas."""

from typing import Final

from figures.calc_vector import loop_arrow
from figures.dsa import Edge, draw_graph
from figures.style import BLUE, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

NODE_R: Final = 21
NODES: Final[dict[str, Point]] = {
    "t": (360, 50), "a": (240, 170), "b": (490, 170), "masa": (360, 290),
}
BRANCHES: Final = (
    ("t", "a", "R1"), ("a", "masa", "R2"), ("t", "b", "R3"), ("b", "masa", "R4"), ("a", "b", "R5"),
)
PILA_X: Final = 110
LABEL_W: Final = 36
LABEL_H: Final = 18
LOOP_R: Final = 22
LOOP_START: Final = 120.0
LOOP_SWEEP: Final = -300.0
MESHES: Final[tuple[tuple[str, Point], ...]] = (
    ("1", (178, 170)), ("2", (360, 128)), ("3", (360, 215)),
)


def _battery_branch(c: Canvas) -> None:
    """La rama de la pila, de masa a t, rodeando el nodo a por la izquierda."""
    (mx, my), (tx, ty) = NODES["masa"], NODES["t"]
    c.arrow([(mx - NODE_R, my), (PILA_X, my), (PILA_X, ty), (tx - NODE_R, ty)])
    mid = (my + ty) / 2
    c.backdrop(PILA_X - LABEL_W / 2, mid - LABEL_H / 2, LABEL_W, LABEL_H, radius=3)
    c.text(PILA_X, mid, "pila", TextStyle(size=SMALL_SIZE, mono=True))


def draw() -> str:
    c = Canvas(560, 330)
    _battery_branch(c)
    edges = [Edge(a, b, label, directed=True) for a, b, label in BRANCHES]
    draw_graph(c, NODES, edges, r=NODE_R)
    for name, (x, y) in MESHES:
        loop_arrow(c, x, y, LOOP_R, start=LOOP_START, sweep=LOOP_SWEEP, color=BLUE)
        c.text(x, y, name, TextStyle(size=SMALL_SIZE, color=BLUE))
    return c.render()
