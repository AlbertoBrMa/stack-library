"""Capítulo 25: la rejilla de Yee en 1D, con Ez y Hy alternados en el espacio y en el tiempo."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

WIDTH, HEIGHT = 640, 350
LEFT, STEP = 150, 150           # x del nodo k-1 y separación entre nodos (Δx)
ROWS = {"n": 270, "n+½": 170, "n+1": 70}
NODE_R = 9
HALF = 8                        # semilado del cuadrado de Hy
NODES = ["k \N{MINUS SIGN} 1", "k", "k + 1"]
HALVES = ["k \N{MINUS SIGN} ½", "k + ½"]
LABEL = TextStyle(size=SMALL_SIZE, color=MUTE)
LEFT_LABEL = TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE)
LINE_START, LINE_END = 110, 520
NAME_X = 540
INDEX_Y, RULER_Y = 300, 324
MATH = TextStyle(anchor="start", italic=True)


def node_x(k: float) -> float:
    return LEFT + k * STEP


def e_node(c: Canvas, k: float, y: float) -> None:
    c.circle(node_x(k), y, NODE_R, fill=BLUE_BG, stroke=BLUE)


def h_node(c: Canvas, k: float, y: float) -> None:
    x = node_x(k)
    corners = [(x - HALF, y - HALF), (x + HALF, y - HALF), (x + HALF, y + HALF),
               (x - HALF, y + HALF)]
    c.polygon(corners, fill=YEL_BG, stroke=YEL)


def link(c: Canvas, start: tuple[float, float], end: tuple[float, float], color: str) -> None:
    c.arrow([start, end], color=color, width=THIN)


def grid(c: Canvas) -> None:
    for row, y in ROWS.items():
        c.line([(LINE_START, y), (LINE_END, y)], color=MUTE, width=THIN, dashed=True)
        c.text(30, y, f"t = {row}", TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    for k, name in enumerate(NODES):
        c.text(node_x(k), INDEX_Y, name, LABEL)
    for k, name in enumerate(HALVES):
        c.text(node_x(k + 0.5), INDEX_Y, name, LABEL)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    grid(c)
    y_e0, y_h, y_e1 = ROWS["n"], ROWS["n+½"], ROWS["n+1"]
    for k in (0.5, 1.5):
        for k_e in (k - 0.5, k + 0.5):
            link(c, (node_x(k_e), y_e0 - NODE_R), (node_x(k), y_h + HALF + 2), BLUE)
    for k_h in (0.5, 1.5):
        link(c, (node_x(k_h), y_h - HALF), (node_x(1), y_e1 + NODE_R + 2), YEL)
    link(c, (node_x(1), y_e0 - NODE_R), (node_x(1), y_e1 + NODE_R + 2), MUTE)
    for k in range(3):
        e_node(c, k, y_e0)
        e_node(c, k, y_e1)
    for k in (0.5, 1.5):
        h_node(c, k, y_h)
    for y, name in ((y_e1, "Ez"), (y_h, "Hy"), (y_e0, "Ez")):
        c.text(NAME_X, y, name, MATH)
    c.text(node_x(0.5) - 16, y_h - 28, "Hy ← Ez de k \N{MINUS SIGN} 1 y k", LEFT_LABEL)
    c.text(node_x(1), y_e1 - 26, "Ez ← su valor anterior y Hy de k ± ½", LABEL)
    c.arrow([(node_x(0), RULER_Y), (node_x(1), RULER_Y)], color=INK, width=THIN, start=True)
    c.text(node_x(0.5), RULER_Y + 14, "Δx", LABEL)
    return c.render()
