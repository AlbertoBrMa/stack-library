"""Capítulo 14: rotación a la derecha (y a la izquierda, que la deshace)."""

from figures.dsa import node_circle
from figures.dsa_trees import subtree, view_title
from figures.style import BLUE, INK, PLAIN, WARM
from figures.svg import Canvas, Point, shorten

R = 17
WIDTH = 460


def edge(c: Canvas, a: Point, b: Point, *, to_subtree: bool = False) -> None:
    end = b if to_subtree else shorten(b, a, R)
    c.line([shorten(a, b, R), end], color=INK)


def view(c: Canvas, top: float, upper: str, lower: str, lower_left: bool) -> None:
    """Un nodo arriba y otro colgando a un lado; tres subárboles A, B, C."""
    cx = WIDTH / 2
    up = (cx, top)
    low = (cx - 60, top + 60) if lower_left else (cx + 60, top + 60)
    edge(c, up, low)
    if lower_left:
        a, b, cc = (low[0] - 40, low[1] + 40), (low[0] + 40, low[1] + 40), (cx + 70, top + 40)
        tops = {"A": a, "B": b, "C": cc}
        edge(c, low, a, to_subtree=True)
        edge(c, low, b, to_subtree=True)
        edge(c, up, cc, to_subtree=True)
    else:
        a, b, cc = (cx - 70, top + 40), (low[0] - 40, low[1] + 40), (low[0] + 40, low[1] + 40)
        tops = {"A": a, "B": b, "C": cc}
        edge(c, up, a, to_subtree=True)
        edge(c, low, b, to_subtree=True)
        edge(c, low, cc, to_subtree=True)
    for name, point in tops.items():
        subtree(c, *point, name, tone=WARM if name == "B" else PLAIN)
    node_circle(c, *up, upper)
    node_circle(c, *low, lower)


def draw() -> str:
    c = Canvas(WIDTH, 470)
    view_title(c, WIDTH / 2, 12, "antes: y arriba, x a su izquierda")
    view(c, 44, "y", "x", lower_left=True)
    mid = 222
    c.arrow([(WIDTH / 2 - 30, mid - 22), (WIDTH / 2 - 30, mid + 10)], color=BLUE)
    c.arrow([(WIDTH / 2 + 30, mid + 10), (WIDTH / 2 + 30, mid - 22)], color=BLUE)
    view_title(c, WIDTH / 2 - 40, mid - 6, "a la derecha sobre y", anchor="end")
    view_title(c, WIDTH / 2 + 40, mid - 6, "a la izquierda sobre x", anchor="start")
    view(c, 270, "x", "y", lower_left=False)
    view_title(c, WIDTH / 2, 456, "recorrido en orden, en los dos: A, x, B, y, C")
    return c.render()
